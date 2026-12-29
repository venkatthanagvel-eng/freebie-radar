export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/api/stats") {
      if (!env.STATS_KV) {
        return Response.json({ total: 0, regions: [] });
      }
      const country = request.cf?.country || "Unknown";
      const total = Number(await env.STATS_KV.get("total") || 0) + 1;
      const regionsRaw = await env.STATS_KV.get("regions");
      const regions = regionsRaw ? JSON.parse(regionsRaw) : {};
      regions[country] = (regions[country] || 0) + 1;

      await Promise.all([
        env.STATS_KV.put("total", String(total)),
        env.STATS_KV.put("regions", JSON.stringify(regions)),
      ]);

      return Response.json({ total, regions });
    }

    return env.ASSETS.fetch(request);
  },
};
