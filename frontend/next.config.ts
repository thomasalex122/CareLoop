import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Allow canvas-based force-graph in browser
  webpack: (config) => {
    config.externals = [...(config.externals || []), { canvas: "canvas" }];
    return config;
  },
  // Turbopack config (Next.js 16+ default bundler)
  turbopack: {},
};

export default nextConfig;
