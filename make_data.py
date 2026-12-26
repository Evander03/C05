from pathlib import Path
import numpy as np
rng=np.random.default_rng(1701)
def save(**arrays):
    np.savez_compressed('data.npz',**{k:a.astype('float32') if a.dtype.kind=='f' else a for k,a in arrays.items()})
L=np.linalg.qr(rng.normal(size=(180,120)))[0]
R=np.linalg.qr(rng.normal(size=(240,120)))[0]
X=(L/np.arange(1,121)**.65)@R.T
save(X=X)
