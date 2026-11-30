// Saves a chat lead (name, email, optional WhatsApp) before the visitor chats with Aurora.
// Leads are kept in Netlify Blobs (store "leads") and shown at aeva.sg/leads.
import { getStore } from "@netlify/blobs";
import { randomUUID } from "node:crypto";

const ALLOWED = [/^https:\/\/(www\.)?aeva\.sg$/, /^https:\/\/[a-z0-9-]+\.netlify\.app$/, /^https?:\/\/localhost(:\d+)?$/];
const hits = new Map();
const limited = (ip) => {
  const now = Date.now(), list = (hits.get(ip) || []).filter((t) => now - t < 3600e3);
  list.push(now); hits.set(ip, list); if (hits.size > 5000) hits.clear();
  return list.length > 10;
};
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const clean = (v, n) => (typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f<>]/g, "").trim().slice(0, n) : "");

export default async (req, context) => {
  if (req.method !== "POST") return json({ error: "method" }, 405);
  const origin = req.headers.get("origin") || "";
  if (origin && !ALLOWED.some((r) => r.test(origin))) return json({ error: "origin" }, 403);
  if (limited(context?.ip || "anon")) return json({ error: "busy" }, 429);

  let b; try { b = await req.json(); } catch { return json({ error: "bad_request" }, 400); }
  if (b.website) return json({ id: randomUUID() }); // honeypot: bots fill the hidden field
  const name = clean(b.name, 80), email = clean(b.email, 120).toLowerCase(), whatsapp = clean(b.whatsapp, 30);
  if (name.length < 2) return json({ error: "name" }, 400);
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return json({ error: "email" }, 400);
  if (whatsapp && !/^[+\d][\d\s()-]{6,}$/.test(whatsapp)) return json({ error: "whatsapp" }, 400);
  if (!b.consent) return json({ error: "consent" }, 400);

  const id = randomUUID(), now = new Date().toISOString();
  const lead = { id, name, email, whatsapp, lang: b.lang === "zh" ? "zh" : "en", page: clean(b.page, 120),
                 created: now, updated: now, consent: true, messages: [] };
  try {
    await getStore({ name: "leads", consistency: "strong" }).setJSON(`lead/${id}`, lead);
  } catch (e) {
    console.error("Lead save failed", e);
    return json({ error: "store" }, 500);
  }
  return json({ id });
};

export const config = { path: "/api/lead" };
