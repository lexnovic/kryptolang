from flask import Flask, jsonify, request

from kryptolang import Kryptolang, VOCABULARY_SIZES


app = Flask(__name__)


def read_payload():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object.")

    passphrase = payload.get("passphrase")
    if not isinstance(passphrase, str) or not passphrase.strip():
        raise ValueError("passphrase must be a non-empty string.")
    return payload


def read_vocabulary_size(payload):
    if "vocabulary_size" not in payload:
        return None
    size = payload["vocabulary_size"]
    if type(size) is not int or size not in VOCABULARY_SIZES:
        choices = ", ".join(str(value) for value in VOCABULARY_SIZES)
        raise ValueError(f"vocabulary_size must be an integer from this list: {choices}.")
    return size


@app.errorhandler(ValueError)
def validation_error(error):
    return jsonify(error=str(error)), 400


@app.post("/process")
def process_text():
    payload = read_payload()
    operation = payload.get("operation")
    if operation not in ("encrypt", "decrypt", "translate", "translate_back"):
        raise ValueError("operation must be encrypt, decrypt, translate or translate_back.")

    text = payload.get("text")
    if not isinstance(text, str):
        raise ValueError("text must be a string.")

    if operation == "decrypt" and "vocabulary_size" in payload:
        raise ValueError("The packet selects its own format and profile.")
    cipher = Kryptolang(payload["passphrase"], vocabulary_size=read_vocabulary_size(payload))
    return jsonify(result=getattr(cipher, operation)(text))


@app.post("/lexicon")
def export_lexicon():
    payload = read_payload()
    size = read_vocabulary_size(payload)
    if size is None and "text" not in payload:
        raise ValueError("Provide text to see its kl2 word forms.")
    cipher = Kryptolang(payload["passphrase"], vocabulary_size=size)
    if "text" in payload:
        return jsonify(format="kl2" if size is None else "kl1", lexicon=cipher.build_lexicon(payload["text"]))
    return jsonify(vocabulary_size=size, lexicon=cipher.base_lexicon)


if __name__ == "__main__":
    app.run(port=5000)
