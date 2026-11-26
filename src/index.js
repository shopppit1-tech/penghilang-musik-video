import { DurableObject } from "cloudflare:workers";

const PORT = 7860;
const INACTIVITY_TIMEOUT_MS = 10 * 60 * 1000;

export class VideoProcessor extends DurableObject {
  starting;
  busy = false;

  constructor(ctx, env) {
    super(ctx, env);
    if (ctx.container.running) {
      void ctx.blockConcurrencyWhile(() =>
        ctx.container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS),
      );
    }
  }

  async fetch(request) {
    if (request.method !== "POST") {
      return Response.json({ detail: "Metode tidak didukung." }, { status: 405 });
    }
    if (this.busy) {
      return Response.json({ detail: "Server sedang memproses video lain. Coba lagi sebentar." }, { status: 429 });
    }
    this.busy = true;
    try {
      this.starting ??= this.startAndWaitForPort().finally(() => {
        this.starting = undefined;
      });
      await this.starting;

      const url = new URL(request.url);
      url.protocol = "http:";
      url.host = "container";
      const forwarded = new Request(url, request);
      forwarded.headers.delete("host");
      return await this.ctx.container.getTcpPort(PORT).fetch(forwarded);
    } finally {
      this.busy = false;
    }
  }

  async startAndWaitForPort() {
    const container = this.ctx.container;
    if (!container.running) {
      container.start({
        image: container.images.base,
        instance: "standard-3",
        enableInternet: true,
      });
    }
    await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);

    const port = container.getTcpPort(PORT);
    let lastError;
    for (let attempt = 0; attempt < 120; attempt += 1) {
      try {
        const response = await port.fetch("http://container/health", {
          signal: AbortSignal.timeout(1000),
        });
        await response.body?.cancel();
        if (response.ok) return;
        throw new Error(`Health check returned ${response.status}`);
      } catch (error) {
        lastError = error;
        await scheduler.wait(500);
      }
    }
    throw new Error("Container tidak siap di port 7860", { cause: lastError });
  }
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (pathname === "/process" || pathname.startsWith("/process/")) {
      const ip = request.headers.get("cf-connecting-ip") || "unknown";
      const { success } = await env.VIDEO_RATE_LIMIT.limit({ key: ip });
      if (!success) {
        return Response.json({ detail: "Batas sementara tercapai. Coba lagi dalam satu menit." }, { status: 429 });
      }
      return env.VIDEO_PROCESSOR.getByName("video-processor").fetch(request);
    }
    return env.ASSETS.fetch(request);
  },
};
