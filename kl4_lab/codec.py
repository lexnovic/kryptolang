"""Reversible English clauses. Punctuation and layout stay in their original slots."""

from dataclasses import dataclass
import re

from .derivation import analyse_word, derive
from .english import Clause, parse_clause, surface
from .grammar import MAX_CLAUSE, form_order
from .lexicon import Lexicon


_WORD = r"[A-Za-z]+(?:['’][A-Za-z]+)*"
_RUN = re.compile(_WORD + r"(?:[ \t]+" + _WORD + r")*")
_GAPS = re.compile(r"([ \t]+)")
_DEPENDENT = {"because", "if", "while", "although", "unless", "since", "when"}
_JOIN = _DEPENDENT | {"and", "but", "or", "so"}


def _case(word, *, legacy_caps=False):
    if word.islower():
        return str.lower
    if word.isupper():
        # A single capital (I, A) carries no separate all-caps signal.
        if len(word) == 1 and not legacy_caps:
            return str.capitalize
        return str.upper
    if word[0].isupper() and word[1:].islower():
        return str.capitalize
    return None


def _segments(words, question):
    """Split at overt conjunctions. A coordinating word stays between clauses."""
    start, dependent = 0, False
    for i, word in enumerate(words):
        lower = word.lower()
        if lower not in _JOIN or (not i and lower == "when" and question):
            continue
        if lower == "and" and i - start <= 4:
            # Keep a coordinated subject such as "Sam and Lily" together.
            joint = parse_clause(words[start:start+MAX_CLAUSE], question)
            if joint and joint.roles[i-start] == "S":
                continue
        if i > start:
            yield start, i, dependent
        start = i + 1
        dependent = lower in _DEPENDENT
    if start < len(words):
        yield start, len(words), dependent


@dataclass(frozen=True)
class Trace:
    words: tuple[str, ...]
    analysis: Clause
    dependent: bool
    target_roles: str
    cue: str
    output: tuple[str, ...]


class KL4(Lexicon):
    """Experimental keyed language. The translation is visible and unauthenticated."""

    def _word(self, word, role=None, *, legacy_caps=False):
        case = _case(word, legacy_caps=legacy_caps)
        if case is None:
            return "a" + self._literal.encode(word)
        positions = [i for i, char in enumerate(word) if char in "'’"]
        if not positions:
            lemma, kind = analyse_word(word.lower())
            if role in ("S", "O") and word.lower() == "saw":
                lemma, kind = "saw", "base"
            if role in ("S", "O") and kind == "third" and derive(lemma, "plural") == word.lower():
                kind = "plural"
            return case(self.encode_word(lemma, kind))
        # A contraction keeps the apostrophe's distance from the right edge.
        if len(positions) == 1:
            i = positions[0]
            spelling = (word[:i] + word[i+1:]).lower()
            form = case(self.encode_word(spelling))
            cut = len(form) - (len(word) - i - 1)
            if cut > 0:
                return form[:cut] + word[i] + form[cut:]
        return "a" + self._literal.encode(word)

    def _read_word(self, word):
        if word.startswith("a"):
            return self._literal.decode(word[1:])
        case = _case(word)
        if not case:
            raise ValueError("Invalid word case.")
        bare = word.replace("'", "").replace("’", "")
        lemma, kind = self.decode_word(bare.lower())
        text = case(derive(lemma, kind))
        if bare != word:
            i = next(i for i, c in enumerate(word) if c in "'’")
            cut = len(text) - (len(word) - i - 1)
            text = text[:cut] + word[i] + text[cut:]
        return text

    def _clause(self, words, clause, dependent, *, legacy_caps=False):
        roles = clause.roles
        order = self.grammar.permutation(roles, clause.question, dependent)
        forms = form_order(roles, clause.tense, clause.number)
        cue = self.cues.encode(roles, forms.index(clause.form), clause.question, dependent)
        negative = any(w in ("not", "never", "cannot") or w.endswith("n't")
                       for w in (word.lower().replace("’", "'") for word in words))
        verb = self.encode_verb(clause.lemma, clause.tense, clause.number,
                                negative=negative and self.grammar.polarity_agreement)
        output = tuple(
            _case(words[i], legacy_caps=legacy_caps)(verb) if roles[i] == "V"
            else self._word(words[i], roles[i], legacy_caps=legacy_caps)
            for i in order
        )
        return Trace(tuple(words), clause, dependent, "".join(roles[i] for i in order), cue, output)

    def _translate(self, text, trace, *, legacy_caps=False):
        if not isinstance(text, str):
            raise ValueError("Expected text.")

        def encode_run(match):
            fields = _GAPS.split(match.group())
            words = fields[::2]
            out = [None] * len(words)
            question = text[match.end():match.end()+1] == "?"
            for start, end, dependent in _segments(words, question):
                group = words[start:end]
                if not 2 <= len(group) <= MAX_CLAUSE:
                    continue
                clause = parse_clause(group, question and not dependent)
                if not clause or not _case(group[clause.roles.index("V")]):
                    continue
                item = self._clause(group, clause, dependent, legacy_caps=legacy_caps)
                if trace is not None:
                    trace.append(item)
                out[start:end] = item.output
                out[start] = item.cue + " " + out[start]
            fields[::2] = [encoded or self._word(word, legacy_caps=legacy_caps)
                           for word, encoded in zip(words, out)]
            return "".join(fields)

        return _RUN.sub(encode_run, text)

    def translate(self, text: str) -> str:
        """Complete KL4 spelling for a receiver with the same model and key."""
        return self._translate(text, None)

    def explain(self, text: str) -> list[Trace]:
        """Return the English clauses recognised, in source order."""
        trace = []
        self._translate(text, trace)
        return trace

    def speech(self, body: str) -> list[str]:
        """Read a complete KL4 line. Literal codes have no prescribed sound."""
        words = re.findall(_WORD, body)
        if any(w.startswith("a") for w in words):
            raise ValueError("Literal spellings have no KL4 pronunciation.")
        if not words:
            raise ValueError("The translation contains no KL4 words to pronounce.")
        return [r.ipa for r in self.pronounce(" ".join(words))]

    def _read_clause(self, fields, pos):
        roles, form_index, question, dependent = self.cues.decode(fields[pos])
        order = self.grammar.permutation(roles, question, dependent)
        pos += 2
        words = [""] * len(roles)
        gaps = []
        for n, source in enumerate(order):
            if pos >= len(fields):
                raise ValueError("Truncated clause.")
            if n:
                gaps.append(fields[pos-1])
            if roles[source] == "V":
                end = pos + 2
                if self.grammar.model == "analytic":
                    end += 4
                    # A third particle marks negative agreement. Ordinary
                    # lexical forms are at least six letters and cues are odd.
                    check = end - 2 if self.grammar.particles_first else end
                    if check < len(fields) and len(fields[check]) == 2:
                        end += 2
                verb = " ".join(fields[pos:end:2])
                case = _case(verb)
                if not case:
                    raise ValueError("Invalid verb case.")
                recovered = self.decode_verb(verb.lower())
                form = form_order(roles, recovered.tense, recovered.number)[form_index]
                words[source] = case(surface(recovered.lemma, form))
                pos = end
            else:
                words[source] = self._read_word(fields[pos])
                pos += 2
        return "".join(w + gap for w, gap in zip(words, gaps + [""])), pos

    def _read_run(self, match):
        fields = _GAPS.split(match.group())
        parts = []
        pos = 0
        while pos < len(fields):
            if pos:
                parts.append(fields[pos-1])
            if fields[pos][0] in self.cues.initials:
                clause, pos = self._read_clause(fields, pos)
                parts.append(clause)
            else:
                parts.append(self._read_word(fields[pos]))
                pos += 2
        return "".join(parts)

    def translate_back(self, text: str) -> str:
        if not isinstance(text, str):
            raise ValueError("Expected a KL4 translation.")
        original = _RUN.sub(self._read_run, text)
        # This checks canonical spelling, including agreement. It is not a MAC.
        # Early v1 translations uppercased the entire spelling of a single
        # capital. Accept those only if the complete old spelling matches.
        if self.translate(original) != text and self._translate(original, None, legacy_caps=True) != text:
            raise ValueError("Inconsistent or noncanonical KL4 translation.")
        return original
