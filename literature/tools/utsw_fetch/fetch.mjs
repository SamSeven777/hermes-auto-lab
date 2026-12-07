#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import process from 'node:process';
import puppeteer from 'puppeteer-extra';
import StealthPlugin from 'puppeteer-extra-plugin-stealth';
puppeteer.use(StealthPlugin());

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 ? process.argv[i + 1] : fallback;
}
const url = arg('url');
const out = arg('out');
const reportPath = arg('report', out ? `${out}.json` : 'fetch-report.json');
const htmlPath = arg('html');
if (!url) {
  console.error('Usage: node fetch.mjs --url URL [--out paper.pdf] [--html page.html] [--report report.json]');
  process.exit(2);
}
if (out) fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
fs.mkdirSync(path.dirname(path.resolve(reportPath)), { recursive: true });
if (htmlPath) fs.mkdirSync(path.dirname(path.resolve(htmlPath)), { recursive: true });

const report = {
  requested_url: url,
  started_at: new Date().toISOString(),
  host_public_ip_note: 'Requests originate from the Hermes host network; verify campus IP separately.',
  status: 'started',
  final_url: null,
  title: null,
  content_type: null,
  http_status: null,
  institutional_access_signals: [],
  pdf_candidates: [],
  saved_pdf: null,
  sha256: null,
  errors: []
};
let browser;
try {
  browser = await puppeteer.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--window-size=1440,1000']
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 1000 });
  await page.setExtraHTTPHeaders({
    'Accept-Language': 'en-US,en;q=0.9',
    'DNT': '1'
  });
  page.on('response', r => {
    const ct = (r.headers()['content-type'] || '').toLowerCase();
    if (ct.includes('application/pdf')) report.pdf_candidates.push(r.url());
  });

  let response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await new Promise(r => setTimeout(r, 12000));
  report.final_url = page.url();
  report.title = await page.title();
  report.http_status = response?.status() ?? null;
  report.content_type = response?.headers()['content-type'] ?? null;

  const bodyText = (await page.evaluate(() => document.body?.innerText || '')).slice(0, 200000);
  const accessPatterns = [
    /UT Southwestern/ig, /UTSW/ig, /University of Texas Southwestern/ig,
    /institutional access/ig, /access provided by/ig, /subscribed by/ig
  ];
  for (const p of accessPatterns) if (p.test(bodyText)) report.institutional_access_signals.push(p.source);

  const links = await page.evaluate(() => Array.from(document.querySelectorAll('a[href]')).map(a => ({
    href: a.href, text: (a.innerText || a.getAttribute('aria-label') || '').trim()
  })).filter(x => /pdf/i.test(x.href) || /pdf|download/i.test(x.text)).slice(0, 100));
  for (const x of links) if (!report.pdf_candidates.includes(x.href)) report.pdf_candidates.push(x.href);

  if (htmlPath) fs.writeFileSync(htmlPath, await page.content());

  const initialCt = (report.content_type || '').toLowerCase();
  if (out && initialCt.includes('application/pdf') && response) {
    const buf = await response.buffer();
    if (buf.subarray(0, 5).toString() === '%PDF-') {
      fs.writeFileSync(out, buf);
      report.saved_pdf = path.resolve(out);
      report.sha256 = crypto.createHash('sha256').update(buf).digest('hex');
      report.status = 'pdf_saved';
    }
  }

  if (out && !report.saved_pdf) {
    const candidates = [...new Set(report.pdf_candidates)]
      .filter(u => /\.pdf(?:$|[?#])|\/doi\/(?:e?pdf)(?:\/|$)|showpdf|pdfdirect|articlepdf/i.test(u))
      .sort((a, b) => {
        const rank = u => {
          if (/\/doi\/(?:e?pdf)(?:\/|$)|showpdf|pdfdirect|articlepdf/i.test(u)) return 3;
          if (/\/articles?\/[^?#]+\.pdf(?:$|[?#])/i.test(u)) return 2;
          if (/supp|support|appendix|esm|sm\.pdf/i.test(u)) return 0;
          return 1;
        };
        return rank(b) - rank(a);
      });
    for (const candidate of candidates) {
      try {
        // Fetch inside the authenticated Chromium page so campus-IP recognition,
        // Cloudflare clearance cookies, browser TLS, and publisher session all carry over.
        const fetched = await page.evaluate(async (u) => {
          const r = await fetch(u, { credentials: 'include', redirect: 'follow' });
          const blob = await r.blob();
          const dataUrl = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result);
            reader.onerror = () => reject(reader.error);
            reader.readAsDataURL(blob);
          });
          return { status: r.status, contentType: r.headers.get('content-type') || '', finalUrl: r.url, dataUrl };
        }, candidate);
        const comma = fetched.dataUrl.indexOf(',');
        const buf = Buffer.from(fetched.dataUrl.slice(comma + 1), 'base64');
        if (buf.subarray(0, 5).toString() === '%PDF-') {
          fs.writeFileSync(out, buf);
          report.saved_pdf = path.resolve(out);
          report.sha256 = crypto.createHash('sha256').update(buf).digest('hex');
          report.content_type = fetched.contentType;
          report.status = 'pdf_saved';
          break;
        }
        report.errors.push(`candidate ${candidate}: HTTP ${fetched.status}, ${fetched.contentType}, not a PDF`);
      } catch (e) {
        report.errors.push(`candidate ${candidate}: ${e.message}`);
      }
    }
  }

  if (report.status !== 'pdf_saved') {
    if (/just a moment|security verification|captcha|access denied/i.test(`${report.title}\n${bodyText.slice(0, 5000)}`)) {
      report.status = 'blocked_by_bot_challenge';
    } else if (/purchase|buy article|subscribe|rent article|access through your institution/i.test(bodyText)) {
      report.status = 'no_automatic_fulltext_access';
    } else {
      report.status = 'landing_page_saved_or_no_pdf_found';
    }
  }
} catch (e) {
  report.status = 'error';
  report.errors.push(e.stack || e.message);
} finally {
  report.finished_at = new Date().toISOString();
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
  if (browser) await browser.close();
  console.log(JSON.stringify(report, null, 2));
  process.exit(report.status === 'pdf_saved' ? 0 : 1);
}
