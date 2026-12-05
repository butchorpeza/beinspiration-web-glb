import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    // three + r3f + postprocessing form one large, rarely-changing chunk;
    // splitting it lets browsers cache it across deploys of your app code.
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('node_modules/three/')) return 'three'
          if (/node_modules\/(@react-three|postprocessing|three-stdlib)/.test(id)) return 'r3f'
        },
      },
    },
    chunkSizeWarningLimit: 1200,
  },
})
