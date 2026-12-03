# Placeholders still to fill in

Public details on the site were taken from Dr. Veeta Dinesh Kabre’s Practo profile, plus contact details, the Khadki address, official hours, and hero copy provided by the clinic.

The website brand is **Kabre Orthopaedic, Spine and Dental Centre**, matching the practice name on Practo.

## Filled in
- Phones: `+91 98222 14737` (`tel:+919822214737`, JSON-LD `+91-9822214737`) and `+91 93254 32521` (`tel:+919325432521`, also a `contactPoint`)
- Email: `drkabre@gmail.com` / `mailto:drkabre@gmail.com`
- Main clinic PIN / locality (Telco Road): `Chinchwad, Pune - 411019` (JSON-LD `postalCode` `411019`)
- Second location: **Kabre Dental, Implant and Research Centre**, Khadki, Pune - 411 003 (JSON-LD `postalCode` `411003`, `addressLocality` `Khadki, Pune`)
- Official clinic hours for both Chinchwad and Khadki (Monday–Saturday 9:00 AM–2:00 PM and 4:00 PM–7:00 PM; Sunday by appointment only)
- Quick Enquiry form: the Worker at `POST /api/enquiry` validates name, email, phone, date, time, service, message length, a honeypot, and a minimum fill-time. After a valid response, the page emails the enquiry to `drkabre@gmail.com` via FormSubmit.co. Cloudflare Email Routing / Email Sending were not used: this account has no domain zone, and the site is on `workers.dev`. FormSubmit was first tried from the Worker itself, but Cloudflare Worker egress IPs were rate-limited (HTTP 429), so the send is done from the visitor’s browser after server-side validation.

## Still pending
- **FormSubmit activation (one-time):** a clearly marked website-setup TEST has already been submitted, and FormSubmit has sent an “Activate Form” email to `drkabre@gmail.com`. Someone with access to that inbox must:
  1. Open the Gmail inbox for `drkabre@gmail.com`.
  2. Look for an email from FormSubmit (also check Spam and Promotions).
  3. Open it and click **Activate Form**.
  4. After that, FormSubmit delivers the held test submission and later Quick Enquiry submissions to that address. No DNS change or account signup is required.
- If FormSubmit later emails a random form endpoint (an alternative to putting the address in the FormSubmit URL), that string can replace the email in the page’s FormSubmit call.

## Other names seen in sources
- One Practo review refers to “Kabre dental clinic”
- The Facebook share link’s Open Graph title is **Kabre Dental, Implant and Research Centre | Pune**. That name is now used for the Khadki branch, as confirmed by the clinic.
- The hero copy uses “Dr. Veeta Dinesh Kabre” (without “Mrs.”), verbatim from the provided welcome text. Other site sections still use “Dr. Mrs. Veeta Dinesh Kabre” where that wording was given earlier.
