import './generate.mjs';
import { readFileSync, existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { createApp } from '../../src/server.mjs';

const dataDir = fileURLToPath(new URL('../../.state/group-meeting-preview/', import.meta.url));
mkdirSync(dataDir,{recursive:true});
const statePath = join(dataDir,createHash('sha256').update('demo-northstar').digest('hex')+'.json');
if (!existsSync(statePath) || process.argv.includes('--reset')) writeFileSync(statePath,readFileSync(new URL('./demo-state.json',import.meta.url)));
const app = createApp({port:4328,dataDir,demoFactory:()=>JSON.parse(readFileSync(new URL('./demo-state.json',import.meta.url),'utf8'))});
await app.listen();
console.log('Group meeting teaching preview: http://127.0.0.1:4328/ (isolated demo, no model calls)');
console.log('Use the in-page reset button, or restart with --reset, to restore this scenario.');
