// Asks `coal check` about a file when it is opened or saved, and `coal fmt` when it is tidied up.
const vscode = require("vscode"), { execFile } = require("child_process");
const fs = require("fs"), path = require("path");
let list;

function coal(args, done) {
  const [command, ...first] = vscode.workspace.getConfiguration("coal").get("command");
  execFile(command, [...first, ...args], { timeout: 20000 }, (error, out, err) => done(error, String(err)));
}

function mistake(text) {
  const m = /^(.*):(\d+):(\d+): (.*)$/m.exec(text);
  return m && { file: m[1], line: +m[2] - 1, column: +m[3] - 1, message: m[4] };
}

function check(doc) {
  if (doc.languageId !== "coal" || doc.uri.scheme !== "file") return;
  coal(["check", doc.fileName], (error, err) => {
    list.clear();
    const m = error && mistake(err);
    // A module has nothing that starts, and that is fine.
    if (!m || m.message.startsWith("nothing starts here")) return;
    const file = path.resolve(path.dirname(doc.fileName), m.file);
    const at = new vscode.Position(m.line, m.column);
    const word = file === doc.fileName && doc.getWordRangeAtPosition(at);
    list.set(vscode.Uri.file(file), [new vscode.Diagnostic(word || new vscode.Range(at, at.translate(0, 1)), m.message, vscode.DiagnosticSeverity.Error)]);
  });
}

function tidy(doc) {
  // Next to the file, because an editor in a sandbox has a /tmp of its own.
  const copy = path.join(path.dirname(doc.fileName), `.${path.basename(doc.fileName)}.${process.pid}.tidy`);
  return new Promise(resolve => {
    fs.writeFileSync(copy, doc.getText());
    coal(["fmt", copy], error => {
      let clean = null;
      try { clean = fs.readFileSync(copy, "utf8"); } finally { fs.unlinkSync(copy); }
      if (error || clean === doc.getText()) return resolve([]);
      resolve([vscode.TextEdit.replace(new vscode.Range(doc.positionAt(0), doc.positionAt(doc.getText().length)), clean)]);
    });
  });
}

exports.activate = context => {
  list = vscode.languages.createDiagnosticCollection("coal");
  context.subscriptions.push(list, vscode.workspace.onDidOpenTextDocument(check), vscode.workspace.onDidSaveTextDocument(check),
    vscode.languages.registerDocumentFormattingEditProvider("coal", { provideDocumentFormattingEdits: tidy }));
  vscode.workspace.textDocuments.forEach(check);
};
exports.mistake = mistake;
