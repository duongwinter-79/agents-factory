// Builds the look of Sổ việc: Tailwind to CSS, the typeface, and the icons the page uses.
// Run it after changing style.css here or any class or icon in factory/web/app.js.
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const web = join(here, "..", "factory", "web");
const packages = join(here, "node_modules");

const font = join(packages, "@fontsource", "be-vietnam-pro");
mkdirSync(join(web, "fonts"), { recursive: true });
for (const part of ["latin", "vietnamese"])
  for (const weight of [400, 500, 600, 700])
    copyFileSync(join(font, "files", `be-vietnam-pro-${part}-${weight}-normal.woff2`), join(web, "fonts", `${part}-${weight}.woff2`));
const licence = (name, folder) => `${name}\n\n${readFileSync(join(folder, "LICENSE"), "utf8").replace(/\r/g, "").trim()}\n`;
writeFileSync(join(web, "LICENSES.txt"), licence("Be Vietnam Pro", font) + "\n\n" + licence("Lucide", join(packages, "lucide-static")));

// Every icon is named in app.js as icon("name") or icon: "name".
const app = readFileSync(join(web, "app.js"), "utf8");
const names = [...new Set([...app.matchAll(/\bicon(?:\(|: )"([a-z0-9-]+)"/g)].map((one) => one[1]))].sort();
const icons = names.map((name) => {
  const drawing = readFileSync(join(packages, "lucide-static", "icons", `${name}.svg`), "utf8").replace(/^[\s\S]*?<svg[^>]*>|<\/svg>\s*$/g, "").replace(/\s*\n\s*/g, "");
  return `<svg id="i-${name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${drawing}</svg>`;
});
const page = join(web, "index.html");
writeFileSync(page, readFileSync(page, "utf8").replace(/(<template id="icons">)[\s\S]*?(<\/template>)/, (_, open, close) => `${open}\n${icons.join("\n")}\n${close}`));

execFileSync(process.execPath, [join(packages, "@tailwindcss", "cli", "dist", "index.mjs"), "-i", join(here, "style.css"), "-o", join(web, "style.css"), "--minify"], { cwd: here, stdio: "inherit" });
console.log(`${names.length} icons`);
