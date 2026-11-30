// In-house visitor tracking for aeva.sg. No cookies, no third parties, no IP addresses stored.
// Each visitor gets an anonymous daily ID (a one-way hash that changes every day), so we can count
// unique visitors without being able to identify anyone. Events are kept in Netlify Blobs ("stats").
import { getStore } from "@netlify/blobs";
import { createHash, randomBytes } from "node:crypto";

const BOT = /bot|crawl|spider|slurp|headless|lighthouse|pingdom|monitor|preview|facebookexternalhit|whatsapp\/|curl|wget|python|axios|node-fetch/i;
const ALLOWED = [/^https:\/\/(www\.)?aeva\.sg$/, /^https:\/\/[a-z0-9-]+\.netlify\.app$/];
const TYPES = new Set(["view", "chat", "lead", "wa"]);
const sgDate = (d = new Date()) => new Date(d.getTime() + 8 * 3600e3).toISOString().slice(0, 10);
const clean = (v, n) => (typeof v === "string" ? v.replace(/[\u0000-\u001f<>"]/g, "").trim().slice(0, n) : "");
const ok = () => new Response(null, { status: 204, headers: { "cache-control": "no-store" } });

function device(ua, w) {
  if (/ipad|tablet/i.test(ua) || (/android/i.test(ua) && !/mobile/i.test(ua))) return "Tablet";
  if (/mobi|iphone|android/i.test(ua) || (w && w < 700)) return "Mobile";
  return "Desktop";
}
function browser(ua) {
  if (/edg\//i.test(ua)) return "Edge";
  if (/samsungbrowser/i.test(ua)) return "Samsung";
  if (/opr\/|opera/i.test(ua)) return "Opera";
  if (/fbav|fban|instagram|line\/|micromessenger|tiktok/i.test(ua)) return "In-app";
  if (/firefox|fxios/i.test(ua)) return "Firefox";
  if (/chrome|crios/i.test(ua)) return "Chrome";
  if (/safari/i.test(ua)) return "Safari";
  return "Other";
}

export default async (req, context) => {
  if (req.method !== "POST") return ok();
  const origin = req.headers.get("origin") || "";
  if (origin && !ALLOWED.some((r) => r.test(origin))) return ok();
  const ua = req.headers.get("user-agent") || "";
  if (!ua || BOT.test(ua)) return ok();
  let b; try { b = JSON.parse(await req.text()); } catch { return ok(); }
  const type = TYPES.has(b.type) ? b.type : null;
  if (!type) return ok();

  const day = sgDate();
  const ip = context?.ip || req.headers.get("x-nf-client-connection-ip") || "";
  const vid = createHash("sha256").update(`${day}|${ip}|${ua}|${process.env.SITE_ID || "aeva"}`).digest("hex").slice(0, 16);
  const ev = {
    t: new Date().toISOString(), type, vid,
    path: clean(b.path, 120) || "/",
    entry: !!b.entry,
    ref: clean(b.ref, 120).toLowerCase(),
    utm: clean(b.utm, 60).toLowerCase(),
    lang: b.lang === "zh" ? "zh" : "en",
    device: device(ua, Number(b.w) || 0),
    browser: browser(ua),
    country: clean(context?.geo?.country?.name || context?.geo?.country?.code || "", 40) || "Unknown"
  };
  try {
    await getStore("stats").setJSON(`ev/${day}/${Date.now()}-${randomBytes(4).toString("hex")}`, ev);
  } catch (e) { console.error("Track failed", e); }
  return ok();
};

export const config = { path: "/api/track" };
