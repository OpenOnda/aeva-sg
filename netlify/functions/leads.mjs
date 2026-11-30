// List of chat leads for aeva.sg/leads. Open while ADMIN_KEY is not set in Netlify; once it is set, the page needs aeva.sg/leads#key=<ADMIN_KEY>.
import { getStore } from "@netlify/blobs";
import { timingSafeEqual, createHash } from "node:crypto";

const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" } });
const fails = new Map();
const same = (a, b) => timingSafeEqual(createHash("sha256").update(a).digest(), createHash("sha256").update(b).digest());

export default async (req, context) => {
  // No ADMIN_KEY set in Netlify = the page is open (no key needed). Add ADMIN_KEY to lock it.
  const pw = (process.env.ADMIN_KEY || "").trim();
  const ip = context?.ip || "anon", now = Date.now();
  const f = (fails.get(ip) || []).filter((t) => now - t < 15 * 60e3);
  if (f.length >= 8) return json({ error: "locked" }, 429);
  const given = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  if (pw && (!given || !same(given, pw))) { f.push(now); fails.set(ip, f); return json({ error: "auth" }, 401); }

  const store = getStore({ name: "leads", consistency: "strong" });
  const url = new URL(req.url);
  if (req.method === "DELETE") {
    const id = url.searchParams.get("id") || "";
    if (!/^[0-9a-f-]{36}$/.test(id)) return json({ error: "bad_request" }, 400);
    await store.delete(`lead/${id}`);
    return json({ ok: true });
  }
  if (req.method !== "GET") return json({ error: "method" }, 405);
  const { blobs } = await store.list({ prefix: "lead/" });
  const leads = (await Promise.all(blobs.map((b) => store.get(b.key, { type: "json" }).catch(() => null)))).filter(Boolean);
  leads.sort((a, b) => (b.updated || b.created).localeCompare(a.updated || a.created));
  return json({ leads });
};

export const config = { path: "/api/leads" };
