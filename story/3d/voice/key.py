import hashlib, os
H = os.path.dirname(os.path.abspath(__file__))
def key(text, ref='ref'): return hashlib.sha1(open(f'{H}/{ref}.wav', 'rb').read() + text.encode()).hexdigest()[:12]   # ref: voice sample, see README
