// Numbers for aeva.sg/stats. Open while LEADS_KEY is not set in Netlify; once it is set, it needs the same key as the leads page.
import { getStore } from "@netlify/blobs";
import { timingSafeEqual, createHash } from "node:crypto";

const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const same = (a, b) => timingSafeEqual(createHash("sha256").update(a).digest(), createHash("sha256").update(b).digest());
const sgDate = (d = new Date()) => new Date(d.getTime() + 8 * 3600e3).toISOString().slice(0, 10);

const SOURCES = [
  [/google\./, "Google"], [/bing\.|duckduckgo|yahoo\.|ecosia|baidu/, "Other search"],
  [/instagram|^ig$/, "Instagram"], [/facebook|fb\.|^fb$|messenger/, "Facebook"], [/tiktok/, "TikTok"],
  [/youtube|youtu\.be/, "YouTube"], [/whatsapp|wa\.me/, "WhatsApp"], [/xiaohongshu|xhslink|rednote/, "Xiaohongshu"],
  [/linkedin|lnkd/, "LinkedIn"], [/t\.co$|twitter|x\.com/, "X"], [/telegram|t\.me/, "Telegram"],
  [/chatgpt|openai|perplexity|claude\.ai|gemini|copilot/, "AI assistants"], [/carousell|99\.co|propertyguru|qanvast|renopedia|hometrust/, "Property & reno sites"]
];
function source(ev) {
  const s = ev.utm || ev.ref;
  if (!s) return "Direct";
  for (const [re, name] of SOURCES) if (re.test(s)) return name;
  return s.replace(/^www\./, "");
}

function summarise(events) {
  const sum = { views: 0, visitors: 0, chats: 0, leads: 0, wa: 0, entries: 0, sources: {}, pages: {}, countries: {}, devices: {}, langs: {}, browsers: {}, hours: Array(24).fill(0) };
  const seen = new Set(), chatV = new Set(), leadV = new Set(), waV = new Set();
  const add = (o, k) => { o[k] = (o[k] || 0) + 1; };
  for (const e of events) {
    if (e.type === "view") {
      sum.views++;
      add(sum.pages, e.path.replace(/^\/zh\//, "/zh/").replace(/\.html$/, "").replace(/\/index$/, "/") || "/");
      sum.hours[new Date(new Date(e.t).getTime() + 8 * 3600e3).getUTCHours()]++;
      if (!seen.has(e.vid)) {
        seen.add(e.vid);
        add(sum.countries, e.country); add(sum.devices, e.device); add(sum.langs, e.lang === "zh" ? "Chinese" : "English"); add(sum.browsers, e.browser);
      }
      if (e.entry) { sum.entries++; add(sum.sources, source(e)); }
    } else if (e.type === "chat") chatV.add(e.vid);
    else if (e.type === "lead") leadV.add(e.vid + e.t);
    else if (e.type === "wa") waV.add(e.vid + e.t);
  }
  sum.visitors = seen.size; sum.chats = chatV.size; sum.leads = leadV.size; sum.wa = waV.size;
  return sum;
}

async function rawDay(store, day) {
  const { blobs } = await store.list({ prefix: `ev/${day}/` });
  const out = [];
  for (let i = 0; i < blobs.length; i += 50) {
    const part = await Promise.all(blobs.slice(i, i + 50).map((b) => store.get(b.key, { type: "json" }).catch(() => null)));
    out.push(...part.filter(Boolean));
  }
  return out;
}

export default async (req, context) => {
  const pw = (process.env.LEADS_KEY || "").trim();
  const given = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  if (pw && (!given || !same(given, pw))) return json({ error: "auth" }, 401);

  const days = Math.min(180, Math.max(1, parseInt(new URL(req.url).searchParams.get("days") || "30", 10) || 30));
  const store = getStore({ name: "stats", consistency: "strong" });
  const today = sgDate();
  const list = [];
  for (let i = days - 1; i >= 0; i--) list.push(sgDate(new Date(Date.now() - i * 864e5)));

  const result = await Promise.all(list.map(async (day) => {
    if (day !== today) {
      const cached = await store.get(`day/${day}`, { type: "json" }).catch(() => null);
      if (cached) return { day, ...cached };
    }
    const s = summarise(await rawDay(store, day));
    if (day !== today) await store.setJSON(`day/${day}`, s).catch(() => {});
    return { day, ...s };
  }));
  return json({ today, days: result });
};

export const config = { path: "/api/stats" };
