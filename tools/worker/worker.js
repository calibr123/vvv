/**
 * panel-gateway — one permanent address in front of a moving tunnel.
 *
 * The panel bakes an address into every exe at link time, and a payload can
 * never be told a new one. A quick tunnel (`*.trycloudflare.com`) dies with its
 * process, so every build made under one goes silent for good after a restart.
 *
 * This Worker is that permanent address. The panel repoints it with
 *
 *     POST /__target   {"url": "https://<live tunnel>"}
 *     header: x-panel-key: <PANEL_KEY>
 *
 * and everything the payload sends (/report, /upload) is forwarded to whatever
 * tunnel is live at that moment. Builds from last month start working again.
 *
 * Storage: KV namespace `TARGET`, key `target`.
 * Secrets:  `wrangler secret put PANEL_KEY`
 */

const TARGET_KEY = "target";

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
  });
}

function isHttpUrl(value) {
  try {
    const parsed = new URL(value);
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
}

async function handleTarget(request, env) {
  // The repoint is the only write; it is keyed, and without the secret the
  // route reports "closed" instead of accepting an address from anyone.
  const key = request.headers.get("x-panel-key") || "";
  if (!env.PANEL_KEY) return json({ error: "PANEL_KEY is not configured" }, 503);
  if (key !== env.PANEL_KEY) return json({ error: "forbidden" }, 403);

  if (request.method === "GET") {
    const current = await env.TARGET.get(TARGET_KEY);
    return json({ target: current || null });
  }

  let payload;
  try {
    payload = await request.json();
  } catch {
    return json({ error: "body must be JSON" }, 400);
  }

  const url = typeof payload?.url === "string" ? payload.url.trim().replace(/\/+$/, "") : "";
  if (!isHttpUrl(url)) return json({ error: "url must be http(s)" }, 400);

  await env.TARGET.put(TARGET_KEY, url);
  return json({ ok: true, target: url });
}

async function proxy(request, env) {
  const target = await env.TARGET.get(TARGET_KEY);
  if (!target) {
    // No address yet: the panel has not published a tunnel. Answering 503 with
    // a sentence is better than a Cloudflare error page the operator can't read.
    return json({ error: "no target published by the panel" }, 503);
  }

  const incoming = new URL(request.url);
  const dest = new URL(incoming.pathname + incoming.search, target);

  const forwarded = new Request(dest, request);
  // The Worker's own host would otherwise be sent as Host and rejected by some
  // tunnels; the destination host is what the backend expects.
  forwarded.headers.set("host", dest.host);

  return fetch(forwarded);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/__target") return handleTarget(request, env);
    if (url.pathname === "/__status") {
      const target = await env.TARGET.get(TARGET_KEY);
      return json({ ok: Boolean(target), target: target || null });
    }

    return proxy(request, env);
  },
};
