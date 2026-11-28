const API_URL = process.env.API_URL || "http://localhost:8000";
/** @type {import('next').NextConfig} */
export default {
  reactStrictMode: true,
  async rewrites() {
    // Browser talks only to this origin; /api/* is proxied to the FastAPI backend (keeps the session cookie same-site).
    return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }];
  },
};
