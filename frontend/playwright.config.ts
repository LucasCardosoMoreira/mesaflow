import { defineConfig } from '@playwright/test'
export default defineConfig({testDir:'./e2e',timeout:40000,fullyParallel:false,workers:1,use:{baseURL:process.env.E2E_URL||'http://localhost:5173',channel:'chrome',headless:true},reporter:[['list'],['json',{outputFile:'test-results/results.json'}]]})
