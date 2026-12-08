"""Vẽ bộ số trong bài và mẫu train để đối chiếu, không dùng thay đánh giá model."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.matplotlib-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from digit_dl.data import load_splits

def main():
    output=ROOT/'figures'
    output.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    values=np.linspace(-4,4,200)
    figure,axes=plt.subplots(1,3,figsize=(11,3.8),layout='constrained')
    for axis,name,result in zip(axes,['ReLU','Sigmoid','Tanh'],[np.maximum(0,values),1/(1+np.exp(-values)),np.tanh(values)]):
        axis.plot(values,result,color='#245ca5',linewidth=2.3)
        axis.axhline(0,color='#ccd3df',zorder=0)
        axis.axvline(0,color='#ccd3df',zorder=0)
        axis.set(title=name,xlabel='z trước activation',ylabel='Đầu ra a')
        axis.grid(alpha=.15)
    figure.suptitle('Activation biến đổi cùng điểm số theo các quy tắc khác nhau',fontweight='bold')
    figure.savefig(output/'activation-functions.png',dpi=150)
    plt.close(figure)
    inputs=np.arange(1,10).reshape(3,3)
    kernel=np.array([[1,0],[0,-1]])
    result=np.full((2,2),-4)
    figure,axes=plt.subplots(1,3,figsize=(10,4),layout='constrained')
    for axis,title,matrix in zip(axes,['Ảnh đầu vào 3×3','Kernel 2×2, bias = 0','Kết quả 2×2'],[inputs,kernel,result]):
        axis.imshow(matrix,cmap='Blues' if title.startswith('Ảnh') else 'coolwarm',vmin=0 if title.startswith('Ảnh') else -4,vmax=9 if title.startswith('Ảnh') else 4)
        for row in range(matrix.shape[0]):
            for column in range(matrix.shape[1]):
                axis.text(column,row,str(matrix[row,column]),ha='center',va='center',fontsize=17,color='white' if (title.startswith('Ảnh') and matrix[row,column]>5) or (not title.startswith('Ảnh') and abs(matrix[row,column])>=3) else 'black')
        axis.set(title=title,xticks=[],yticks=[])
    axes[0].add_patch(Rectangle((-.5,-.5),2,2,fill=False,color='#e28b24',linewidth=3))
    figure.suptitle('Ô trên trái: 1×1 + 2×0 + 4×0 + 5×(−1) = −4',fontweight='bold')
    figure.savefig(output/'convolution-by-hand.png',dpi=150)
    plt.close(figure)
    splits=load_splits()
    figure,axes=plt.subplots(2,5,figsize=(9,4.7),layout='constrained')
    for label,axis in enumerate(axes.flat):
        index=next(int(index) for index in splits.train if splits.labels[index]==label)
        axis.imshow(splits.images[index],cmap='gray',vmin=0,vmax=16,interpolation='nearest')
        axis.set(title=f'Nhãn {label}',xticks=[],yticks=[])
    figure.suptitle('Mười ví dụ từ train — ảnh gốc xám 8×8',fontweight='bold')
    figure.savefig(output/'digit-samples.png',dpi=150)
    plt.close(figure)
    print('Đã vẽ ba hình minh họa tại:',output)
    return 0

if __name__=='__main__': raise SystemExit(main())
