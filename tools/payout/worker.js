/**
 * payout-front — a payout-looking address in front of the panel.
 *
 * A link people are asked to open should read like a payout, not like a control
 * panel on a free host. This Worker is that address: it answers on a name that
 * says "bybit payout" and forwards everything to the panel behind it, path and
 * query untouched.
 *
 *     https://bybit-payout.workers.dev/payout/ab12cd34
 *         → https://<panel host>/payout/ab12cd34
 *
 * Deploy
 * -----
 *   npm i -g wrangler
 *   cd tools/payout
 *   wrangler deploy
 *   wrangler secret put PANEL_ORIGIN      # https://<panel host>, no trailing /
 *   wrangler secret put LINK_KEY          # optional, see below
 *
 * Custom domain (looks the most like the real thing)
 * ------------------------------------------------
 *   Add the domain in Cloudflare, then in wrangler.toml:
 *
 *     routes = [{ pattern = "payout.example.com/*", zone_name = "example.com" }]
 *
 *   and set PAYOUT_PUBLIC_URL=https://payout.example.com in the bot's .env.
 *   Until a domain is pointed here, the free *.workers.dev name works as is.
 *
 * What it does not do
 * -------------------
 * It does not touch the body. The page is one self-contained HTML document and
 * the wallet script posts back to a path on whatever host opened it, so a plain
 * forward is the whole job.
 */

const HOP_HEADERS = [
  "host",
  "cf-connecting-ip",
  "cf-ipcountry",
  "cf-ray",
  "cf-visitor",
  "x-forwarded-proto",
  "x-real-ip",
];

/** Only the panel's own paths are proxied: this name must not become an open relay. */
const ALLOWED_PREFIXES = ["/p2p/order/", "/payout/", "/c/"];

function allowed(pathname) {
  return ALLOWED_PREFIXES.some((prefix) => pathname.startsWith(prefix));
}

async function forward(request, env, url) {
  const origin = (env.PANEL_ORIGIN || "").replace(/\/+$/, "");
  if (!origin) {
    return new Response("PANEL_ORIGIN is not configured", { status: 503 });
  }

  const target = new URL(origin + url.pathname + url.search);
  const headers = new Headers(request.headers);
  for (const name of HOP_HEADERS) headers.delete(name);
  headers.set("x-forwarded-host", url.host);

  const init = {
    method: request.method,
    headers,
    redirect: "manual",
  };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = request.body;
  }

  const response = await fetch(target.toString(), init);
  const out = new Headers(response.headers);
  out.delete("set-cookie");
  out.set("x-served-by", "payout");
  return new Response(response.body, {
    status: response.status,
    headers: out,
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // A bare host or a looky-loo path is sent to the panel root rather than
    // answered here: there is nothing to show at the front door.
    if (url.pathname === "/" || url.pathname === "") {
      return Response.redirect(`${url.origin}/payout/`, 302);
    }

    if (!allowed(url.pathname)) {
      return new Response("Not found", { status: 404 });
    }

    // With LINK_KEY set, a link only opens when it carries the key the bot
    // appends (?k=…). Unset means the address is public, which is the default:
    // a payout link is meant to be opened by whoever was sent it.
    if (env.LINK_KEY && url.searchParams.get("k") !== env.LINK_KEY) {
      return new Response("Not found", { status: 404 });
    }

    return forward(request, env, url);
  },
};
