# Kabre Centre website

Public website for **Kabre Orthopaedic, Spine and Dental Centre**.

The practice has two locations in Pune:

- **Main clinic** — Kabre Orthopaedic, Spine and Dental Centre, Chinchwad, Pune - 411019
- **Khadki branch** — Kabre Dental, Implant and Research Centre, Khadki, Pune - 411 003

Live site: [https://kabre-dental-clinic.kinjlak-kalia.workers.dev/](https://kabre-dental-clinic.kinjlak-kalia.workers.dev/)

The site is a Cloudflare Worker that serves static assets from `public/`, with a small Worker script for the Quick Enquiry API.

## Project structure

- `public/` — HTML, CSS, JavaScript, images, and other static files
- `src/worker.js` — Worker entry (`POST /api/enquiry` validation, then static assets)
- `src/_headers` — Content-Type rules for uploaded assets (including the SVG logo)
- `wrangler.jsonc` — Worker name `kabre-dental-clinic`, assets binding, `run_worker_first` for `/api/*`
- `content/` — source copy used for the hero, doctors, services, and Why Us sections
- `assets/logo/` — logo artwork and `build_logo.py`
- `PLACEHOLDERS.md` — contact details already filled in, and any one-time steps still outstanding
- `IMAGE-SOURCES.md` — notes on photograph sources

## Run locally

```bash
npx wrangler dev
```

You will need a Cloudflare account. If you are not already logged in, run `npx wrangler login` first, then start the dev server and open the local URL it prints (usually `http://127.0.0.1:8787`).

## Deploy

```bash
npx wrangler login
npx wrangler deploy
```

This deploys to the existing Worker `kabre-dental-clinic`. The current live URL is `https://kabre-dental-clinic.kinjlak-kalia.workers.dev/`.

## Quick Enquiry form

Visitors submit the form on the site to `#enquiry`. The page posts to `POST /api/enquiry` on the Worker, which checks required fields (name, email, phone, date, time, service), length limits, a honeypot field, and a minimum fill time.

After a valid response, the page emails the enquiry to the clinic via [FormSubmit.co](https://formsubmit.co/). The first submission asks FormSubmit to send an **Activate Form** email to the clinic address; someone with access to that inbox must click the link once. After activation, later enquiries are delivered by email.

Cloudflare Email Routing and Email Sending are not used, because this project is on `workers.dev` and the account has no custom domain zone.

No Worker secrets are required for FormSubmit in the current setup. If you later switch to a service that needs an access key (for example Web3Forms), store it as a Worker secret and never commit the value:

```bash
npx wrangler secret put WEB3FORMS_ACCESS_KEY
```

## Placeholders

See [PLACEHOLDERS.md](PLACEHOLDERS.md) for filled-in phone numbers, email, addresses, hours, and any remaining one-time steps (such as FormSubmit activation).
