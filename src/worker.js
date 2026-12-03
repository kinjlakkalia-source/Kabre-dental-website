/**
 * Quick Enquiry API.
 *
 * Cloudflare Email Routing / Email Sending are not available on this
 * account (workers.dev, no custom domain or zone).
 *
 * FormSubmit.co is used to email the clinic. Direct calls from this
 * Worker were rejected with HTTP 429 (rate limit) on Cloudflare egress
 * IPs, including the first attempt, while the same request from a
 * normal network succeeded. This Worker therefore validates the
 * submission (required fields, length limits, honeypot, minimum fill
 * time) and returns { ok, status: "validated" }. The page then posts
 * to FormSubmit from the visitor's browser.
 */
const MIN_FILL_MS = 3000;
const MAX_FILL_MS = 24 * 60 * 60 * 1000;
const SERVICES = new Set([
  "Orthopaedic Services",
  "Spine Care",
  "Pain Management Services",
  "Ozone Therapy & Stem Cell Therapy",
  "Dental Services",
  "Dental Services for CGHS & ECHS Beneficiaries",
  "Consultation for Other Medical Conditions",
  "Other / not sure",
]);

function json(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}

function isEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

function phoneDigits(value) {
  return String(value || "").replace(/\D/g, "");
}

async function readBody(request) {
  const type = request.headers.get("content-type") || "";
  if (type.includes("application/json")) {
    return await request.json();
  }
  const form = await request.formData();
  const data = {};
  for (const [key, value] of form.entries()) {
    if (typeof value === "string") data[key] = value;
  }
  return data;
}

function validate(data) {
  const name = String(data.name || "").trim();
  const email = String(data.email || "").trim();
  const phone = String(data.phone || "").trim();
  const date = String(data.date || "").trim();
  const time = String(data.time || "").trim();
  const service = String(data.service || "").trim();
  const message = String(data.message || "").trim();
  const honey = String(data.company || data.website || "").trim();
  const startedRaw = data.started_at;

  if (honey) return { ok: false, code: "rejected", status: 400, error: "rejected" };

  if (!name) return { ok: false, status: 400, error: "Please enter your full name.", field: "name" };
  if (name.length > 120) return { ok: false, status: 400, error: "Name is too long.", field: "name" };
  if (!email) return { ok: false, status: 400, error: "Please enter your email address.", field: "email" };
  if (email.length > 120 || !isEmail(email)) {
    return { ok: false, status: 400, error: "Enter a valid email, such as name@example.com.", field: "email" };
  }
  const digits = phoneDigits(phone);
  if (!phone) return { ok: false, status: 400, error: "Please enter a phone number.", field: "phone" };
  if (digits.length < 8 || digits.length > 15) {
    return { ok: false, status: 400, error: "Enter a valid phone number (8–15 digits).", field: "phone" };
  }
  if (!date) return { ok: false, status: 400, error: "Please choose a preferred date.", field: "date" };
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return { ok: false, status: 400, error: "Enter a valid date.", field: "date" };
  if (!time) return { ok: false, status: 400, error: "Please choose a preferred time.", field: "time" };
  if (!/^\d{2}:\d{2}/.test(time)) return { ok: false, status: 400, error: "Enter a valid time.", field: "time" };
  if (!service) return { ok: false, status: 400, error: "Please select a service.", field: "service" };
  if (!SERVICES.has(service)) return { ok: false, status: 400, error: "Please select a listed service.", field: "service" };
  if (message.length > 1000) return { ok: false, status: 400, error: "Message is too long.", field: "message" };

  if (startedRaw === undefined || startedRaw === null || startedRaw === "") {
    return { ok: false, code: "rejected", status: 400, error: "rejected" };
  }
  const started = Number(startedRaw);
  if (!Number.isFinite(started)) return { ok: false, code: "rejected", status: 400, error: "rejected" };
  const elapsed = Date.now() - started;
  if (elapsed < MIN_FILL_MS || elapsed > MAX_FILL_MS) {
    return { ok: false, code: "rejected", status: 400, error: "rejected" };
  }

  return { ok: true, values: { name, email, phone, date, time, service, message } };
}

async function handleEnquiry(request) {
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: { "cache-control": "no-store" } });
  }
  if (request.method !== "POST") {
    return json(405, { ok: false, error: "Method not allowed." });
  }

  let data;
  try {
    data = await readBody(request);
  } catch {
    return json(400, { ok: false, error: "Please check the form and try again." });
  }

  const checked = validate(data);
  if (!checked.ok) {
    return json(checked.status, {
      ok: false,
      code: checked.code || "invalid",
      error: checked.error,
      field: checked.field,
    });
  }

  return json(200, { ok: true, status: "validated" });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/enquiry") {
      return handleEnquiry(request);
    }
    return env.ASSETS.fetch(request);
  },
};
