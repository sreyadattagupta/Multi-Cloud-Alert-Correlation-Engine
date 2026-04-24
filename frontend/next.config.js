/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8080';
    return [
      { source: '/api/:path*', destination: `${backendUrl}/api/:path*` },
      { source: '/webhook/:path*', destination: `${backendUrl}/webhook/:path*` },
    ];
  },
};

module.exports = nextConfig;
