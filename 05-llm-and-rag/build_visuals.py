"""Vẽ số học attention,offset chunk và kết quả offline theo đúng đơn vị."""
import os
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.matplotlib-cache'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from library_rag.learning import scaled_attention

def main():
    output=ROOT/'figures'
    output.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    figure,axes=plt.subplots(1,2,figsize=(9,4),layout='constrained')
    result,weights=scaled_attention([[1,0]],[[1,0],[0,1]],[[10,0],[0,20]])
    axes[0].bar(['Key 1','Key 2'],weights[0],color=['#245ca5','#d88322'])
    for index,value in enumerate(weights[0]): axes[0].text(index,value+.025,f'{value:.4f}',ha='center')
    axes[0].set(title='Một query chọn trọng số cho hai value',ylabel='Attention weight',ylim=(0,1))
    _,causal=scaled_attention(np.eye(3),np.eye(3),np.eye(3),causal=True)
    axes[1].imshow(causal,cmap='Blues',vmin=0,vmax=1)
    for row in range(3):
        for column in range(3): axes[1].text(column,row,f'{causal[row,column]:.3f}',ha='center',va='center',color='white' if causal[row,column]>.5 else 'black')
    axes[1].set(title='Mask causal: tương lai có weight 0',xticks=range(3),yticks=range(3),xticklabels=[1,2,3],yticklabels=[1,2,3],xlabel='Vị trí key',ylabel='Vị trí query')
    figure.savefig(output/'attention-and-mask.png',dpi=150)
    plt.close(figure)
    figure,axis=plt.subplots(figsize=(9,4),layout='constrained')
    ranges=[(0,100),(80,180),(160,260),(240,340),(320,350)]
    for index,(start,end) in enumerate(ranges):
        axis.barh(index,end-start,left=start,height=.55,color='#245ca5',alpha=.85)
        axis.text(end+4 if end-start<60 else (start+end)/2,index,f'[{start},{end})',ha='left' if end-start<60 else 'center',va='center',color='black' if end-start<60 else 'white')
        if index: axis.axvspan(start,min(start+20,end),color='#d88322',alpha=.07)
    axis.set(yticks=range(5),yticklabels=[f'Chunk {index+1}' for index in range(5)],xlabel='Vị trí ký tự trong text 350 ký tự',title='Max 100 ký tự, overlap 20 — chunk cuối ngắn hơn',xlim=(0,400))
    axis.invert_yaxis()
    figure.savefig(output/'chunk-overlap.png',dpi=150)
    plt.close(figure)
    report_path=ROOT/'outputs'/'library-capstone'/'evaluation-test-offline.json'
    if report_path.is_file():
        report=json.loads(report_path.read_text())
        values=[report['document_recall_at_3'],report['mean_fact_term_coverage_proxy'],report['abstention_accuracy']]
        labels=['Recall tài liệu@3\nChỉ câu có đáp án','Dữ kiện xuất hiện\nProxy từ khóa','Quyết định trả lời/từ chối\nTất cả 10 câu']
        figure,axis=plt.subplots(figsize=(9,4.4),layout='constrained')
        axis.bar(labels,values,color=['#245ca5','#7491b8','#d88322'])
        for index,value in enumerate(values): axis.text(index,value+.025,f'{value:.2f}',ha='center')
        axis.set(ylim=(0,1.16),ylabel='Tỷ lệ theo mẫu số riêng',title='Offline trích đoạn: một metric cao chưa đủ cho toàn hệ')
        figure.savefig(output/'offline-evaluation-limits.png',dpi=150)
        plt.close(figure)
    print('Đã vẽ hình tại:',output)
    return 0

if __name__=='__main__': raise SystemExit(main())
