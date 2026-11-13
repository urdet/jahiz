import { defineConfig } from '@playwright/test';
export default defineConfig({testDir:'tests',timeout:60000,expect:{timeout:15000},use:{baseURL:process.env.JAHIZ_TEST_URL||'http://127.0.0.1:5173',headless:true,launchOptions:{executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--disable-gpu'] }},workers:1,reporter:'list'});
