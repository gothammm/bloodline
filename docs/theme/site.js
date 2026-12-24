// Theme, menu, copy buttons and search. The pages read fine without any of it.
const root = document.documentElement
try {
  const saved = localStorage.getItem("theme")
  if (saved) root.dataset.theme = saved
} catch {}

document.addEventListener("DOMContentLoaded", () => {
  const $ = (id) => document.getElementById(id)

  const isDark = () => (root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches)
  const label = () => { $("theme").textContent = isDark() ? "Light" : "Dark"; $("theme").setAttribute("aria-label", `Use ${isDark() ? "light" : "dark"} colors`) }
  $("theme").addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark"
    try { localStorage.setItem("theme", root.dataset.theme) } catch {}
    label()
  })
  label()

  $("menu").addEventListener("click", () => {
    $("menu").setAttribute("aria-expanded", $("nav").classList.toggle("open"))
  })

  // The clipboard API only exists on HTTPS and localhost, so fall back to selecting the text.
  for (const figure of document.querySelectorAll(".code")) {
    const button = document.createElement("button")
    button.type = "button"
    button.textContent = "Copy"
    button.addEventListener("click", async () => {
      const code = figure.querySelector("code")
      let done = false
      try { await navigator.clipboard.writeText(code.textContent); done = true } catch {
        getSelection().selectAllChildren(code)
        done = document.execCommand("copy")
        if (done) getSelection().removeAllRanges()
      }
      button.textContent = done ? "Copied" : "Press Ctrl-C"
      setTimeout(() => { button.textContent = "Copy" }, 1500)
    })
    figure.append(button)
  }

  const input = $("search"), list = $("results")
  let index
  const load = async () => (index ??= await (await fetch("/search.json")).json())
  const show = async () => {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean)
    if (!words.length) { list.hidden = true; return }
    const typed = input.value
    const all = await load()
    if (input.value !== typed) return
    const score = (e) => words.reduce((sum, w) => {
      const title = e.t.toLowerCase()
      const hit = title.startsWith(w) ? 6 : title.includes(w) ? 4 : `${e.p ?? ""} ${e.x}`.toLowerCase().includes(w) ? 1 : -99
      return sum + hit
    }, 0)
    const hits = all.map((e) => [score(e), e]).filter(([s]) => s > 0).sort((a, b) => b[0] - a[0]).slice(0, 8)
    list.replaceChildren(...hits.map(([, e]) => {
      const item = document.createElement("li"), a = document.createElement("a"), small = document.createElement("small")
      a.href = "/" + e.u
      a.textContent = e.p ? `${e.p}: ${e.t}` : e.t
      small.textContent = e.x.length > 90 ? e.x.slice(0, 90).replace(/\s\S*$/, "") + "…" : e.x
      a.append(small)
      item.append(a)
      return item
    }))
    if (!hits.length) {
      const item = document.createElement("li"), p = document.createElement("p")
      p.textContent = `Nothing matches “${typed}”.`
      item.append(p)
      list.append(item)
    }
    list.hidden = false
  }
  input.addEventListener("input", show)
  input.addEventListener("focus", show)
  document.addEventListener("click", (e) => { if (!e.target.closest(".search")) list.hidden = true })
  document.addEventListener("keydown", (e) => {
    const typing = /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)
    if (e.key === "/" && !typing && !e.metaKey && !e.ctrlKey) { e.preventDefault(); input.focus() }
    if (e.key === "Escape") { list.hidden = true; input.blur() }
    if (list.hidden || !["ArrowDown", "ArrowUp"].includes(e.key)) return
    const links = [...list.querySelectorAll("a")], at = links.indexOf(document.activeElement)
    if (!links.length) return
    e.preventDefault()
    const next = at + (e.key === "ArrowDown" ? 1 : -1)
    next < 0 ? input.focus() : links[Math.min(next, links.length - 1)].focus()
  })
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") list.querySelector("a")?.click() })
})
