import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // The backend only allows this origin (CORS), so stop with an error instead of moving to another port.
  server: { port: 5173, strictPort: true },
});
