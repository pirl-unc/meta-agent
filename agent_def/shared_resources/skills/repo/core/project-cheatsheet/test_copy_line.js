// What a click on something copyable does, driven against a stub of the few
// things the page's script touches, once for each answer a browser can give:
// the modern clipboard call allowed, that call refused, and no clipboard call
// at all. It also drives the two clicks that must copy nothing: one on a link,
// and one that ends a selection the reader made with the mouse. The page is
// the argument, and the script is read out of it, so what runs here is what
// the reader's browser runs.
//
//     node test_copy_line.js PROJECT_CHEATSHEET.html
//
// test_cheatsheet.py runs this where the image carries node, and says so where
// it does not.
const fs = require("fs");
const page = fs.readFileSync(process.argv[2], "utf8");
const found = page.match(/<script>([\s\S]*?)<\/script>/);
if (!found) {
  console.log("FAIL  the page carries no script");
  process.exit(1);
}
const source = found[1];

// how: text, exec, clipboard, inside ("a" for a click inside a link),
//      selection (what the reader has selected by hand), on ("code" for a
//      click on the command itself)
function run(how) {
  const note = { textContent: "", className: "" };
  const code = { textContent: how.text };
  const line = {
    tagName: "LI",
    attrs: { "data-copy": how.text },
    getAttribute(k) { return this.attrs[k]; },
    querySelector() { return code; },
  };
  // What the click landed on, and what it finds above itself.
  const target = {
    closest(sel) {
      if (sel === "a") { return how.inside === "a" ? {} : null; }
      if (sel === "code") { return how.on === "code" ? code : null; }
      if (sel === "[data-copy]") { return line; }
      return null;
    },
  };
  const handlers = {};
  let selected = false, execCalled = false;
  const empty = { forEach() {}, querySelectorAll() { return empty; } };
  const document = {
    getElementById(id) { return id === "said" ? note : null; },
    querySelector() { return null; },
    querySelectorAll() { return empty; },
    addEventListener(kind, fn) { handlers[kind] = fn; },
    createElement() {
      return { style: {}, setAttribute() {}, select() { selected = true; },
               setSelectionRange() {} };
    },
    createRange() {
      return { selectNodeContents() { selected = true; } };
    },
    body: { appendChild() {}, removeChild() {} },
    execCommand() { execCalled = true; return how.exec; },
  };
  const navigator = how.clipboard
    ? { clipboard: { writeText: (t) => how.clipboard(t) } } : {};
  const window = {
    getSelection: () => ({
      toString() { return how.selection || ""; },
      removeAllRanges() {}, addRange() {},
    }),
  };
  window.getSelection.toString = () => how.selection || "";
  new Function("document", "navigator", "window", "localStorage", "location",
               "setTimeout", "clearTimeout", source)(
    document, navigator, window, null, { pathname: "/x" },
    setTimeout, clearTimeout);
  handlers.click({ target: target, preventDefault() {} });
  return { note,
           get execCalled() { return execCalled; },
           get selected() { return selected; } };
}

const failures = [];
function expect(ok, what) {
  console.log((ok ? "ok    " : "FAIL  ") + what);
  if (!ok) failures.push(what);
}

let got = "";
let r = run({ text: "cd /proj/x", exec: false,
              clipboard: (t) => { got = t; return Promise.resolve(); } });
setTimeout(() => {
  expect(got === "cd /proj/x",
         "the browser that allows the modern call is handed the command");
  expect(r.note.textContent === "copied", "the page says it copied");

  r = run({ text: "cd /proj/x", exec: true,
            clipboard: () => Promise.reject(new Error("refused")) });
  setTimeout(() => {
    expect(r.execCalled,
           "a refused modern call falls back to the textarea every browser copies");
    expect(r.note.textContent === "copied", "the fallback says it copied too");

    r = run({ text: "cd /proj/x", exec: false, clipboard: null });
    expect(r.execCalled && r.selected,
           "where both refuse, the command is selected for the reader");
    expect(/copy key/.test(r.note.textContent),
           "and the page says to press the copy key");

    got = "";
    r = run({ text: "cd /proj/x", exec: false, inside: "a",
              clipboard: (t) => { got = t; return Promise.resolve(); } });
    expect(got === "" && !r.execCalled,
           "a click on a link opens the link and copies nothing");

    got = "";
    r = run({ text: "cd /proj/x", exec: false, selection: "some words",
              clipboard: (t) => { got = t; return Promise.resolve(); } });
    expect(got === "" && !r.execCalled,
           "a click that ends a selection the reader made copies nothing");

    got = "";
    r = run({ text: "cd /proj/x", exec: false, selection: "cd /proj",
              on: "code",
              clipboard: (t) => { got = t; return Promise.resolve(); } });
    setTimeout(() => {
      expect(got === "cd /proj/x",
             "a click on the command itself copies it whole, selected or not");
      console.log(`\n${failures.length} expectation(s) failed`);
      process.exit(failures.length ? 1 : 0);
    }, 10);
  }, 10);
}, 10);
