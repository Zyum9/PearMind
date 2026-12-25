import hashlib, os
H = os.path.dirname(os.path.abspath(__file__))
def key(text): return hashlib.sha1(open(f'{H}/ref.wav', 'rb').read() + text.encode()).hexdigest()[:12]
