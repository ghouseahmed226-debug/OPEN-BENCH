import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: process.env.NEXT_OUTPUT_MODE === "export" ? "export" : "standalone",
  images: { unoptimized: true },
};

export default nextConfig;
