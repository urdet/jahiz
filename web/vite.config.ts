import { defineConfig,loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
export default defineConfig(({mode})=>({plugins:[react(),tailwindcss()],server:{proxy:{'/api':loadEnv(mode,'.','JAHIZ_').JAHIZ_API_URL||'http://127.0.0.1:8000'}}}));
