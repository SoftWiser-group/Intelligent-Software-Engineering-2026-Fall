"""Optional publication charts. Requires Matplotlib and a Chinese font."""
from env import ROOT,RESULT
import os,json
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from pathlib import Path
f=os.getenv('CJK_FONT','/System/Library/Fonts/Hiragino Sans GB.ttc')
fm.fontManager.addfont(f)
mpl.rcParams.update({'font.family':fm.FontProperties(fname=f).get_name(),'axes.unicode_minus':False,'svg.fonttype':'path','font.size':15})
D=ROOT/'charts'; D.mkdir(exist_ok=True)
ink='#142E43'; sea='#007968'; grey='#527084'; blue='#4A82B9'; light='#9DAFBC'; grid='#DDE5E8'; gold='#B95319'
data=json.loads((RESULT/'replay.json').read_text())
first=json.loads((RESULT/'official.json').read_text())
match=json.loads((RESULT/'matched.json').read_text())
def total(f):return sum(x[f] for x in match)
def find(m,w=0,k=0):
    return next(x for x in data if (x['method'],x['window'],x['k'])==(m,w,k))
def setup(title,sub,note):
    fig=plt.figure(figsize=(14,7.2),facecolor='white')
    fig.text(.04,.885,title,fontsize=26,color=ink,weight='bold')
    fig.text(.04,.799,sub,fontsize=15.5,color=grey)
    fig.text(.04,.042,note,color=grey,fontsize=12)
    return fig
def finish(fig,name):
    for ext in ['png','svg']:
        fig.savefig(D/(name+'.'+ext),dpi=180)
    plt.close(fig)
def panel(fig,names,nums,labels,colors,left,width,limit,title,names_on=True):
    a=fig.add_axes([left,.15,width,.515])
    a.barh(range(len(nums)),nums,color=colors,height=.5)
    a.set(xlim=(0,limit),ylim=(len(nums)-.5,-.5))
    for j,v in enumerate(nums):
        a.text(v+limit*.022,j,labels[j],va='center',color=ink,fontsize=15)
        if names_on:a.text(-.035*limit,j,names[j],ha='right',va='center',color=ink,fontsize=15)
    a.set_title(title,fontsize=16,pad=14,loc='left',color=sea)
    a.axis('off')
raw=sum(x['original_tokens'] for n,x in json.loads((RESULT/'v03.json').read_text()).items() if not n.startswith('oversize:'))
fig=setup('原版压缩后，447 条关键信息保留了 419 条','ctxslim v0.3.0 原版复现与记忆扩展对比，覆盖 23 类输出和 3 个重复执行场景。','数据来自 ctxslim 原仓库的合成基准。Token 由本地算法估算，检查项衡量文本是否可见。')
labs=['无压缩','原版 v0.3','原版加 8 条记忆']; c=[light,blue,sea]
v=[raw,first[0]['tokens'],first[1]['tokens']];h=[447,first[0]['hit'],first[1]['hit']]
panel(fig,labs,v,[f'{x:,}' for x in v],c,.195,.37,395000,'工具输出总量（估算 token）')
panel(fig,labs,h,[f'{x}/447' for x in h],c,.60,.365,645,'保留的检查项',False)
finish(fig,'01-baseline')
fig=setup('同样的额外预算，路径记忆比补回旧摘要多命中 6 次','保留最近两轮压缩输出，每次决策中，两种补充方式的额外 token 上限相同。','SWE-bench Verified 公开轨迹回放，20 条轨迹、180 个决策点。命中表示可找到下一步引用的旧路径。')
labs=['最近两轮','再补旧摘要末尾','再补 8 条路径']; c=[light,blue,sea]
v=[total('base'),total('base')+total('tail_spent'),total('base')+total('allowance')]
h=[total('baseline_hits'),total('tail_hits'),total('memory_hits')]
panel(fig,labs,v,[f'{x:,}' for x in v],c,.2,.362,303000,'累计估算 token')
panel(fig,labs,h,[f'{x}/94   {x/94:.1%}' for x in h],c,.595,.38,154,'旧路径命中次数及覆盖率',False)
finish(fig,'02-matched')
fig=setup('路径上限设为 4、8 或 16 条时，均命中 85 次','固定最近两轮输出，改变每次最多补回的路径数。继续增加到 32 条，命中数进一步提升。','每种设置均回放相同的 20 条轨迹。容量选择属于样本内探索，仍需在其他仓库验证。')
ks=[0,1,2,4,8,16,32,64]
group=[find('frequency' if k else 'window',2,k) for k in ks]
for col,(key,title,low,high,color) in enumerate([('hits','命中次数（共 94 次）',70,97,sea),('tokens','累计估算 token（万）',17,30,blue)]):
    a=fig.add_axes([.081+col*.49,.22,.385,.448])
    y=[x[key]/(10000 if col else 1) for x in group]
    a.plot(range(len(ks)),y,marker='o',ms=8,lw=2.5,color=color)
    a.set_ylim(low,high);a.set_xlim(-.4,7.4);a.set_xticks(range(len(ks)),ks)
    a.set_title(title,loc='left',pad=12,color=ink,fontsize=16)
    a.set_xlabel('每次最多补回的路径数',labelpad=10,fontsize=13,color=grey)
    a.tick_params(length=0,labelsize=12,colors=grey,pad=7)
    a.spines[:].set_visible(False);a.grid(axis='y',color=grid)
    for i,z in enumerate(y):a.annotate(f'{z:.1f}' if col else f'{z:.0f}',(i,z),xytext=(0,10),textcoords='offset points',ha='center',color=color,fontsize=13)
finish(fig,'03-ablation')
