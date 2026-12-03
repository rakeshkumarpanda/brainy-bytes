# 2.1 Model extraction and theft: protecting the model itself
# Example "watermark" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A model watermark check (backdoor style): the owner trained the model to give secret answers on secret inputs.
# A copied model often keeps them, which helps prove the copy.
SECRET_KEYS = {"key-input-17": "class 3", "key-input-42": "class 1", "key-input-88": "class 7"}

def check_watermark(model_answer):
    hits = sum(model_answer(k) == v for k, v in SECRET_KEYS.items())
    return hits, len(SECRET_KEYS)

suspect_model = lambda k: {"key-input-17": "class 3", "key-input-42": "class 1", "key-input-88": "class 2"}.get(k)
innocent_model = lambda k: "class 0"
print("suspect matches:", check_watermark(suspect_model))
print("innocent matches:", check_watermark(innocent_model))
