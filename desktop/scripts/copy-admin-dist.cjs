const fs = require('node:fs');
const path = require('node:path');
const source = path.resolve(__dirname, '../../admin/dist');
const target = path.resolve(__dirname, '../admin-dist');
if (!fs.existsSync(source)) {
  console.error('Admin build folder not found. Run the Admin build first.');
  process.exit(1);
}
fs.rmSync(target, { recursive: true, force: true });
fs.cpSync(source, target, { recursive: true });
console.log(`Copied Admin SPA: ${source} -> ${target}`);
