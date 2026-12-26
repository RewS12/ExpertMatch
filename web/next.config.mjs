export default {experimental:{cpus:2},async rewrites(){return [{source:'/api/:path*',destination:(process.env.API_URL||'http://api:8000')+'/:path*'}]}}
