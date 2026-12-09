/**
 * 一次构建两个前端产物：
 *   1. 后台 AI 面板  → ai_assistant/static/ai_assistant/panel/{app.js,app.css}
 *   2. 业务 SPA      → webapp/static/webapp/{app.js,app.css}
 *
 * 用 Rollup 而不是 Vite：目标环境里 esbuild 的原生子进程会被安全策略拦掉
 * （spawn EPERM），Rollup + @vue/compiler-sfc 是纯 JS，整条链路不需要原生二进制。
 */
import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { fileURLToPath } from 'node:url'

import { parse, compileScript } from '@vue/compiler-sfc'
import { rollup } from 'rollup'

const here = (p) => fileURLToPath(new URL(p, import.meta.url))
const vueRuntime = here('node_modules/vue/dist/vue.runtime.esm-browser.prod.js')

const vueAlias = {
  name: 'vue-runtime-alias',
  resolveId(source) {
    return source === 'vue' ? vueRuntime : null
  },
}

const vueSfc = {
  name: 'vue-sfc',
  transform(code, id) {
    if (!id.endsWith('.vue')) return null
    const { descriptor, errors } = parse(code, { filename: id })
    if (errors.length) {
      this.error(errors.map((e) => e.message).join('\n'))
    }
    const scopeId = createHash('sha1').update(id).digest('hex').slice(0, 8)
    const compiled = compileScript(descriptor, {
      id: scopeId,
      inlineTemplate: true,
      isProd: true,
    })
    return { code: compiled.content, map: compiled.map }
  },
}

async function bundle(input, outputFile) {
  const build = await rollup({
    input,
    plugins: [vueAlias, vueSfc],
    onwarn(warning, warn) {
      if (warning.code === 'CIRCULAR_DEPENDENCY') return
      warn(warning)
    },
  })
  await build.write({ file: outputFile, format: 'es', sourcemap: false })
  await build.close()
}

async function concat(files, target) {
  const parts = []
  for (const file of files) {
    parts.push(await readFile(file, 'utf8'))
  }
  await writeFile(target, parts.join('\n'), 'utf8')
}

// ---------------------------------------------------------------------------
// 1) 后台面板
const panelDir = here('../ai_assistant/static/ai_assistant/panel/')
await mkdir(panelDir, { recursive: true })
await bundle(here('src/main.js'), panelDir + 'app.js')
await copyFile(here('src/styles.css'), panelDir + 'app.css')
console.log('面板构建完成 ->', panelDir)

// 2) 业务 SPA（复用了面板的样式，保证 AI 悬浮窗一致）
const spaDir = here('../webapp/static/webapp/')
await mkdir(spaDir, { recursive: true })
await bundle(here('spa/src/main.js'), spaDir + 'app.js')
await concat([here('src/styles.css'), here('spa/src/styles.css')], spaDir + 'app.css')
console.log('SPA 构建完成  ->', spaDir)

// 前端产物要同步到 STATIC_ROOT，否则 DEBUG=0 时加载不到新文件
try {
  const { execFileSync } = await import('node:child_process')
  execFileSync('../.venv/Scripts/python.exe', ['../manage.py', 'collectstatic', '--noinput'], {
    stdio: 'inherit',
  })
} catch (err) {
  console.warn('collectstatic 跳过：', err.message)
}
