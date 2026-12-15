#include "repl/experiment_flags.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QSaveFile>
#include <QStandardPaths>
#include <QVector>

#include <optional>

namespace trowel {

namespace {

// A token of the trivial s-expression subset the two experiment sources use.
struct Tok {
    enum Kind { Open, Close, Atom, Str } kind;
    QString text;  // the atom's spelling, or the string's contents
};

// Tokenize `text`, dropping `;` line comments, nestable `#| ... |#` block
// comments and the contents of string literals' escapes.  `[`/`(` open and
// `]`/`)` close; anything else up to whitespace or a delimiter is an atom.
//
// This is NOT a turmeric reader.  It is enough to find a literal key and its
// list in a manifest or in experiments.tur, and to not find one that only
// appears inside a comment or a string.
QVector<Tok> tokenize(const QString& text) {
    QVector<Tok> toks;
    const int n = text.size();
    int i = 0;
    while (i < n) {
        const QChar c = text.at(i);
        const QChar next = (i + 1 < n) ? text.at(i + 1) : QChar();
        if (c.isSpace()) { ++i; continue; }
        if (c == ';') {
            while (i < n && text.at(i) != '\n') ++i;
            continue;
        }
        if (c == '#' && next == '|') {
            int depth = 1;
            i += 2;
            while (i < n && depth > 0) {
                const QChar a = text.at(i);
                const QChar b = (i + 1 < n) ? text.at(i + 1) : QChar();
                if (a == '#' && b == '|') { ++depth; i += 2; }
                else if (a == '|' && b == '#') { --depth; i += 2; }
                else ++i;
            }
            continue;
        }
        if (c == '[' || c == '(') { toks.append({Tok::Open, QString(c)}); ++i; continue; }
        if (c == ']' || c == ')') { toks.append({Tok::Close, QString(c)}); ++i; continue; }
        if (c == '"') {
            QString str;
            ++i;
            while (i < n && text.at(i) != '"') {
                if (text.at(i) == '\\' && i + 1 < n) ++i;
                str.append(text.at(i++));
            }
            ++i;  // past the closing quote
            toks.append({Tok::Str, str});
            continue;
        }
        const int start = i;
        while (i < n) {
            const QChar a = text.at(i);
            if (a.isSpace() || a == '[' || a == ']' || a == '(' || a == ')'
                || a == '"' || a == ';')
                break;
            ++i;
        }
        toks.append({Tok::Atom, text.mid(start, i - start)});
    }
    return toks;
}

// An experiment name as `tur` stores it: a keyword's leading `:` dropped
// (`:fancy-rows`, `fancy-rows` and `"fancy-rows"` are one name).
QString experimentName(const Tok& t) {
    if (t.kind == Tok::Atom && t.text.startsWith(':')) return t.text.mid(1);
    return t.text;
}

// Find `key` (e.g. ":experiments") as a token and read its value: a `[...]`
// or `(...)` list of names, or -- the user file allows it -- one bare name.
// nullopt when the key is absent, so "no key" and "an empty list" differ: the
// second is a project opting out.  A key whose value is something else
// (computed, say) reads as absent, and the caller falls through.
std::optional<QStringList> scanKeyList(const QString& text, const QString& key) {
    const QVector<Tok> toks = tokenize(text);
    for (int i = 0; i < toks.size(); ++i) {
        if (toks[i].kind != Tok::Atom || toks[i].text != key) continue;
        if (i + 1 >= toks.size()) return std::nullopt;
        const Tok& v = toks[i + 1];
        if (v.kind == Tok::Atom && !v.text.startsWith(':'))
            return QStringList{experimentName(v)};
        if (v.kind != Tok::Open) return std::nullopt;
        QStringList names;
        for (int j = i + 2; j < toks.size(); ++j) {
            if (toks[j].kind == Tok::Close) return names;
            if (toks[j].kind == Tok::Open) return std::nullopt;  // not a flat list
            names << experimentName(toks[j]);
        }
        return std::nullopt;  // unterminated
    }
    return std::nullopt;
}

// Search upward from `dir` for a `build.tur` file.
QString findBuildTur(const QString& dir) {
    QString current = dir;
    for (int i = 0; i < 32; ++i) {  // bounded climb
        // `tur` accepts either manifest name; the plain one wins when both
        // sit in one directory.
        for (const char* name : {"build.tur", "build.tur.sweet"}) {
            const QString candidate = QDir(current).filePath(QString::fromLatin1(name));
            if (QFileInfo::exists(candidate)) return candidate;
        }
        const QString parent = QDir(current).path();
        if (parent == current) break;  // reached root
        current = QDir(current).filePath(QStringLiteral(".."));
        current = QDir(current).canonicalPath();
        if (current.isEmpty()) break;
    }
    return {};
}

} // namespace

QString ExperimentsFilePath() {
    const QString xdg = qEnvironmentVariable("XDG_CONFIG_HOME");
    QString configDir;
    if (!xdg.isEmpty()) {
        configDir = xdg + QStringLiteral("/turmeric");
    } else {
        configDir = QStandardPaths::writableLocation(
                        QStandardPaths::GenericConfigLocation)
                    + QStringLiteral("/turmeric");
    }
    return QDir(configDir).filePath(QStringLiteral("experiments.tur"));
}

QString EnsureExperimentsFile() {
    const QString path = ExperimentsFilePath();
    if (QFile::exists(path)) return path;

    QDir().mkpath(QFileInfo(path).absolutePath());
    QSaveFile f(path);
    if (f.open(QIODevice::WriteOnly)) {
        f.write(
            ";; ~/.config/turmeric/experiments.tur\n"
            ";;\n"
            ";; Experimental features to enable across all projects. Names\n"
            ";; must match `tur experiments`. A project's build.tur\n"
            ";; :experiments list takes precedence over this file, even an\n"
            ";; empty one.\n"
            ";;\n"
            ";; An unknown name stops every `tur` command, the REPL included,\n"
            ";; with error TUR-E0310 until it is fixed -- Trowel does not\n"
            ";; validate them.\n"
            "\n"
            ":enable []\n");
        f.commit();
    }
    return path;
}

ResolvedExperiments ResolveExperiments(const QString& workingDir) {
    ResolvedExperiments result;

    // 1. build.tur :experiments — project owner's decision, wins outright.
    if (!workingDir.isEmpty()) {
        const QString buildTur = findBuildTur(workingDir);
        if (!buildTur.isEmpty()) {
            QFile f(buildTur);
            if (f.open(QIODevice::ReadOnly | QIODevice::Text)) {
                // The manifest's key is `:experiments` (pkg.c), not the user
                // file's `:enable`. Present, even empty, it is the source and
                // the user file is ignored; an empty list is an opt-out.
                const auto names = scanKeyList(QString::fromUtf8(f.readAll()),
                                               QStringLiteral(":experiments"));
                if (names) {
                    result.names = *names;
                    result.source = QStringLiteral("build.tur");
                    result.optedOut = names->isEmpty();
                    return result;
                }
            }
        }
    }

    // 2. User settings file — applied only when the project has no :experiments.
    const QString userPath = ExperimentsFilePath();
    if (QFile::exists(userPath)) {
        QFile f(userPath);
        if (f.open(QIODevice::ReadOnly | QIODevice::Text)) {
            const auto names = scanKeyList(QString::fromUtf8(f.readAll()),
                                           QStringLiteral(":enable"));
            if (names) {
                result.names = *names;
                result.source = QStringLiteral("user settings");
                return result;
            }
        }
    }

    // 3. No experiments.
    return result;
}

} // namespace trowel
