// Serves the videos. A static file on a Worker may be at most 25 MiB and cannot be read in part, which Safari
// needs and every browser uses to jump. So build.py cuts each video into small static pieces, and this Worker
// joins the pieces a request asks for. It reads no cookies, takes no input and stores nothing.
import manifest from "./videos.json";

const SECURITY = {
  "strict-transport-security": "max-age=31536000; includeSubDomains",
  "x-content-type-options": "nosniff",
  "content-security-policy": "default-src 'none'; frame-ancestors 'none'",
  "cross-origin-resource-policy": "same-origin", // other sites cannot embed the videos
  "referrer-policy": "strict-origin-when-cross-origin",
};

const plain = (status, text, headers = {}) =>
  new Response(text, { status, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store", ...SECURITY, ...headers } });

/** One byte range as [first, last]; null when there is none to honor (send the whole file); false when it cannot be met. */
export function parseRange(header, size) {
  const m = /^bytes=(\d*)-(\d*)$/.exec((header || "").trim());
  if (!m || (m[1] === "" && m[2] === "")) return null;
  if (m[1] === "") {
    const n = Number(m[2]);
    return n === 0 ? false : [Math.max(0, size - n), size - 1];
  }
  const first = Number(m[1]), last = m[2] === "" ? size - 1 : Math.min(Number(m[2]), size - 1);
  if (m[2] !== "" && Number(m[2]) < first) return null;
  return first >= size ? false : [first, last];
}

const piece = async (env, video, i) => {
  const res = await env.ASSETS.fetch(new Request(`https://assets.invalid/pieces/${video.sha256.slice(0, 16)}/${String(i).padStart(3, "0")}.bin`));
  if (res.status !== 200) throw new Error(`piece ${i} of ${video.sha256.slice(0, 16)}: ${res.status}`);
  return res;
};

async function pump(env, video, first, last, opening, writable) {
  const size = manifest.pieceSize, from = Math.floor(first / size), to = Math.floor(last / size);
  try {
    for (let i = from; i <= to; i++) {
      const res = i === from ? opening : await piece(env, video, i);
      const lo = i === from ? first - i * size : 0, end = Math.min(size, video.size - i * size);
      const hi = i === to ? last - i * size + 1 : end;
      if (lo === 0 && hi === end) {
        await res.body.pipeTo(writable, { preventClose: true });
      } else {
        const part = new Uint8Array(await res.arrayBuffer()).subarray(lo, hi);
        const writer = writable.getWriter();
        await writer.write(part);
        writer.releaseLock();
      }
    }
    await writable.close();
  } catch (err) {
    await writable.abort(err).catch(() => {}); // the viewer jumped or left, or a piece failed: end the response short
  }
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const video = Object.hasOwn(manifest.videos, url.pathname) ? manifest.videos[url.pathname] : null;
    if (request.method !== "GET" && request.method !== "HEAD") return plain(405, "Method not allowed\n", { allow: "GET, HEAD" });
    if (!video) return env.ASSETS.fetch(request); // the 404 page

    const etag = `"${video.sha256.slice(0, 32)}"`;
    const headers = new Headers({
      ...SECURITY,
      "accept-ranges": "bytes",
      etag,
      // The page asks for each video with ?v=<its checksum>, so that address never changes meaning.
      "cache-control": url.searchParams.get("v") === video.sha256.slice(0, 12) ? "public, max-age=31536000, immutable" : "public, max-age=300",
    });
    const seen = (request.headers.get("if-none-match") || "").split(",").map((t) => t.trim().replace(/^W\//, ""));
    if (seen.includes(etag) || seen.includes("*")) return new Response(null, { status: 304, headers });

    const ifRange = request.headers.get("if-range");
    const range = ifRange && ifRange !== etag ? null : parseRange(request.headers.get("range"), video.size);
    if (range === false) return plain(416, "Range not satisfiable\n", { "content-range": `bytes */${video.size}` });

    const [first, last] = range || [0, video.size - 1], length = last - first + 1;
    headers.set("content-type", "video/mp4");
    headers.set("content-length", String(length));
    if (range) headers.set("content-range", `bytes ${first}-${last}/${video.size}`);
    const status = range ? 206 : 200;
    if (request.method === "HEAD") return new Response(null, { status, headers });

    let opening;
    try {
      opening = await piece(env, video, Math.floor(first / manifest.pieceSize));
    } catch (err) {
      console.error(err.message);
      return plain(503, "The video is not available right now. Please try again.\n", { "retry-after": "30" });
    }
    const { readable, writable } = new FixedLengthStream(length);
    ctx.waitUntil(pump(env, video, first, last, opening, writable));
    return new Response(readable, { status, headers });
  },
};
