import {mkdirSync,copyFileSync} from 'node:fs'
mkdirSync('public',{recursive:true})
for(const f of ['index.html','sw.js','manifest.webmanifest','icon.svg']) copyFileSync(f,'public/'+f)
