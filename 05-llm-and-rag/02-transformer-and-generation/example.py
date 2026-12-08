"""Attention số nhỏ và causal mask; không gọi LLM."""
import numpy as np
from library_rag.learning import scaled_attention,stable_softmax

def main():
    output,weights=scaled_attention([[1,0]],[[1,0],[0,1]],[[10,0],[0,20]])
    print('Trọng số:',weights.round(6).tolist(),'; output:',output.round(6).tolist())
    output,weights=scaled_attention(np.eye(3),np.eye(3),np.eye(3),causal=True)
    print('Causal weights:',weights.round(4).tolist())
    print('Softmax logits [2,1,0] ở T=2:',stable_softmax(np.array([2,1,0])/2).round(4).tolist())
    print('Nhánh training thật: tiny_lm.py cần extra neural; đây chỉ là lab số học.')

if __name__=='__main__': main()
