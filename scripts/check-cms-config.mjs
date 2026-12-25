// Validates public/admin/config.yml against Sveltia CMS's own JSON schema (shipped in @sveltia/cms),
// checks that every patterns compiles, and that each file collection points at a real file whose
// top-level keys match its fields. Run in CI before the build.
import { readFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { load as loadYaml } from 'js-yaml';
import Ajv from 'ajv';
import { SITE_URL } from '../site.mjs';

const pkgDir = path.join('node_modules', '@sveltia', 'cms');
const schema = JSON.parse(readFileSync(path.join(pkgDir, 'schema/sveltia-cms.json'), 'utf8'));
const config = loadYaml(readFileSync('public/admin/config.yml', 'utf8'));
const errors = [];

for (const k of ['site_url', 'display_url']) {
  if (config[k] !== SITE_URL) errors.push(`${k} is ${config[k]}, but site.mjs says ${SITE_URL}`);
}

const ajv = new Ajv({ allErrors: true, strict: false, validateFormats: false, logger: false });
if (!ajv.validate(schema, config)) {
  for (const e of ajv.errors ?? [])
    errors.push(`schema: ${e.instancePath || '/'} ${e.message} ${JSON.stringify(e.params)}`);
}

const walk = (fields, where) => {
  for (const f of fields ?? []) {
    const at = `${where}.${f.name}`;
    if (typeof f.name !== 'string' || typeof f.widget !== 'string') errors.push(`${at}: needs a name and a widget`);
    for (const k of ['required', 'unique', 'i18n', 'multiple', 'allow_add']) {
      if (k in f && typeof f[k] !== 'boolean' && k !== 'i18n') errors.push(`${at}: "${k}" must be true or false`);
    }
    if (f.pattern) {
      try {
        new RegExp(f.pattern[0]);
      } catch (e) {
        errors.push(`${at}: pattern does not compile (${e.message})`);
      }
    }
    walk(f.fields, at);
    if (f.field) walk([f.field], at);
  }
};

for (const c of config.collections ?? []) {
  for (const file of c.files ?? []) {
    const where = `${c.name}/${file.name}`;
    walk(file.fields, where);
    if (!existsSync(file.file)) {
      errors.push(`${where}: ${file.file} does not exist`);
      continue;
    }
    if (file.format === 'json') {
      const data = JSON.parse(readFileSync(file.file, 'utf8'));
      const names = file.fields.map((f) => f.name);
      for (const k of Object.keys(data))
        if (!names.includes(k)) errors.push(`${where}: ${file.file} has "${k}", not in fields`);
    }
  }
}

if (errors.length) {
  console.error(`CMS config has ${errors.length} problem(s):\n- ${errors.join('\n- ')}`);
  process.exit(1);
}
console.log('CMS config OK');
