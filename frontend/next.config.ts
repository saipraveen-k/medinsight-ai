import type { NextConfig } from 'next'

const backend = process.env.BACKEND_URL ?? 'http://localhost:8000'

const config: NextConfig = {
  output: 'standalone',
  turbopack: { root: __dirname },
  rewrites: async () => [
    { source: '/api/health', destination: `${backend}/health` },
    { source: '/api/:path*', destination: `${backend}/api/:path*` },
  ],
}

export default config
