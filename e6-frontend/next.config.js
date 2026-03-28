/** @type {import('next').NextConfig} */
const nextConfig = {
  // Permite chamar a Core API sem problemas de CORS durante desenvolvimento
  async rewrites() {
    return [
      {
        source: '/api/core/:path*',
        destination: `${process.env.NEXT_PUBLIC_CORE_API_URL || 'http://localhost:8001'}/api/v1/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
