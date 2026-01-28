
import { defineConfig } from '@hey-api/openapi-ts';

export default defineConfig({
  input: 'http://localhost:8080/openapi.json', // sign up at app.heyapi.dev
  output: 'src/client',
  outputFormat: 'ts',
});