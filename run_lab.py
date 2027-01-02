# 与初始 Notebook 等价的命令行示范。提交前仍需补写 Notebook。
import matplotlib
matplotlib.use("Agg")
# 学生修改 ① 运行前先猜，猜错同样有价值。
prediction = "把幂迭代次数从 0 提到 3，随机 SVD（A）相对精确截断（B）的误差差距会先快速缩小、再逐渐变平：0→1 的改善最明显，之后每多一轮幂迭代的收益越来越小；A 的误差不会低于同秩最优的 B；同时各轮种子之间的波动会随幂迭代次数增加而明显收窄。"
why = "X 的 120 个非零奇异值按 j^-0.65 衰减，第 10 与第 11 个奇异值很接近（比值约 0.94）。不做幂迭代时，仅有的 15 个随机方向容易混入第 11 层之后的尾部能量；每做一次 X(XᵀQ) 相当于把奇异值提升到 2v+1 次方，尾部的相对权重按 0.94^(2v+1) 被压低，所以前几轮改善大；但误差存在 Eckart–Young 下界 0.521607，越接近下界可改进的空间越小，因而后期收益递减。"
# 学生修改 ② 第一次保留 None。第二次把 None 改为 2 或 4，写明理由。
extra = 2  # 自选 extra=2：v=1 时部分种子误差比仍略高于 1.01，v=3 已非常接近下界，补 v=2 能看清 1→3 的过渡拐点
code='C05'
factor='幂迭代次数'
metric='相对 Frobenius 误差'
nameA,nameB='随机 SVD','精确截断'
fields='误差比,正交性误差,主乘法次数'
default_values=[0, 1, 3]
assert extra in [None]+[2, 4], '先从给定的两个安全值中选一个'
values=sorted(default_values+([] if extra is None else [extra]))
seeds=[17,29,43]
print(factor,values,metric)

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from sklearn.preprocessing import StandardScaler
from time import perf_counter
import sys, sklearn, scipy, matplotlib, json
from IPython.display import display
# 固定数值库线程数，避免小矩阵计算时反复创建工作线程。
limit = threadpool_limits(limits=1)
def split(n,s,ntrain):
    idx=np.random.default_rng(s).permutation(n)
    return idx[:ntrain],idx[ntrain:]
def standard(X,i,j):
    scale=StandardScaler().fit(X[i])
    return scale.transform(X[i]),scale.transform(X[j])
details=[]
def note(v,s,method,a,b,c):
    details.append([v,s,method,a,b,c])
with np.load('data.npz',allow_pickle=False) as f:
    for key in f.files:
        arr=f[key]
        if key=='X': arr=arr.astype(float)
        globals()[key]=arr
        print(key,arr.shape,'min/max:',round(arr.min(),4),round(arr.max(),4))
assert np.isfinite(X).all()

assert list(X.shape)==[180, 240]
out=Path('output')
out.mkdir(exist_ok=True)

def student(X,Q):
    # 两次矩阵乘法完成幂迭代一步：先算 X.T @ Q (240×15)，再左乘 X 得 (180×15)，不生成 180×180 的 X @ X.T
    return X @ (X.T @ Q)

used_demo=False
def experiment(v,s):
    global used_demo
    k=10
    G=np.random.default_rng(s).normal(size=(X.shape[1],k+5))
    Q=np.linalg.qr(X@G)[0]
    for _ in range(v):
        P=student(X,Q)
        if P is None:
            used_demo=True
            P=(X@X.T)@Q
        Q=np.linalg.qr(P)[0]
    U,d,V=np.linalg.svd(Q.T@X,full_matrices=False)
    rec=Q@(U[:,:k]*d[:k])@V[:k]
    all_d=np.linalg.svd(X,compute_uv=False)
    ref=np.linalg.norm(all_d[k:])/np.linalg.norm(all_d)
    err=np.linalg.norm(X-rec)/np.linalg.norm(X)
    note(v,s,'rSVD',err/ref,np.linalg.norm(Q.T@Q-np.eye(k+5)),2+2*v)
    return err,ref


a0,b0=experiment(default_values[0],17)
print('设置',default_values[0],metric)
print('A',nameA,round(float(a0),6),'  B',nameB,round(float(b0),6))
print('附表 a,b,c =',fields)
print('第一条明细',details[0])


rows=[]
details.clear()
for v in values:
    for s in seeds:
        a,b=experiment(v,s)
        rows.append([v,s,float(a),float(b)])
res=pd.DataFrame(rows,columns=['value','seed','A','B'])
detail=pd.DataFrame(details,columns=['value','seed','method','a','b','c'])
assert not res.duplicated(['value','seed']).any()
assert np.isfinite(res[['A','B']]).all().all()
assert len(res)==len(values)*len(seeds)
display(res.round(6))
summary=res.groupby('value')[['A','B']].agg(['mean','std','median'])
display(summary.round(6))
print('标准差描述不同轮次的波动，不能直接解释成置信区间。')



fig,ax=plt.subplots(figsize=(7,3.8),layout='constrained')
for k,col,mark in [('A','#106c74','o'),('B','#ca572c','s')]:
    g=res.groupby('value')[k]
    ax.plot(g.mean().index,g.mean(),marker=mark,label=k,c=col,ls='-' if k=='A' else '--')
    ax.scatter(res.value,res[k],alpha=.28,color=col,s=24)
ax.set(xlabel='Setting',ylabel='Metric',title=code+'   /   mean and individual runs')
ax.set_xticks(values,[str(x) for x in values])
if code=='E03': ax.set_yscale('log')
ax.grid(axis='y',alpha=.2)
ax.legend()
fig.savefig(out/'compare.png',dpi=160)
plt.close()
print('横轴',factor,'  纵轴',metric)
print('A =',nameA,'  B =',nameB,'。若看似只有一条线，请检查两列是否重合。')


focus=default_values[1]
one=detail[(detail.value==focus)&(detail.seed==17)]
print('误差比的最大值、最小值及均值')
display(detail.groupby('value').a.agg(['max','min','mean']))

# 我的额外核验：核对两种乘法次序等价性，并统计中间矩阵规模（对应 evidence.csv 第 1 条 / src/randomized_svd.py）
G0 = np.random.default_rng(17).normal(size=(X.shape[1], 15))
Q0, _ = np.linalg.qr(X @ G0, mode='reduced')
P_student = student(X, Q0)
P_naive = (X @ X.T) @ Q0
Z_check = X.T @ Q0
print('student 输出形状', P_student.shape, '| 先算 X.T @ Q 的中间形状', Z_check.shape, '元素数', Z_check.size)
print('显式 X @ X.T 形状', (X @ X.T).shape, '元素数', (X @ X.T).size, '→ 中间存储比', (X @ X.T).size / Z_check.size)
print('两种次序最大绝对差', float(np.max(np.abs(P_student - P_naive))), '相对 Frobenius 差', float(np.linalg.norm(P_student - P_naive) / np.linalg.norm(P_naive)))
assert P_student.shape == (180, 15)
assert np.linalg.norm(P_student - P_naive) / np.linalg.norm(P_naive) < 1e-14
from src.randomized_svd import power_iteration_step
assert np.allclose(power_iteration_step(X, Q0), P_student, rtol=0, atol=1e-14)
print('src.randomized_svd.power_iteration_step 与 student 结果一致')

observation = "在 180×240 模拟矩阵（B 恒为 0.521607）上，幂迭代次数 0、1、2、3 对应的 A 三轮均值依次为 0.645805、0.529144、0.522551、0.521785，三轮标准差从 0.040856 降到 0.000126。最突出的是 v=0、seed=43：误差比 1.328128（A=0.692761），而无幂迭代的 seed=29 误差比只有 1.185516；自选档 v=2 时三轮误差比最大仅 1.002947，各轮的基正交性误差均小于 2.0e-15。"
limit_of_claim = "结论只适用于固定随机源 1701 生成的这一张 180×240 模拟幂律谱矩阵和 3 个投影种子，不能外推到真实数据或衰减更慢的奇异值谱；这 3 个种子只是同一矩阵上随机投影方向的重复，不是 3 个独立总体样本，标准差不能当作置信区间；此外整体 Frobenius 误差接近最优，也不等于截断边界处（第 10 与第 11）奇异方向已经完全对齐。"

res.to_csv(out/'results.csv',index=False,encoding='utf-8-sig')
detail.to_csv(out/'detail.csv',index=False,encoding='utf-8-sig')
summary.to_csv(out/'summary.csv',encoding='utf-8-sig')
meta=dict(code=code,factor=factor,metric=metric,A=nameA,B=nameB,abc=fields,values=values,seeds=seeds,
          prediction=prediction,why=why,observation=observation,limit_of_claim=limit_of_claim,
          python=sys.version.split()[0],numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,
          sklearn=sklearn.__version__,matplotlib=matplotlib.__version__)
(out/'protocol.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
todo=[]
if extra is None: todo.append('增加一档自选设置，保留默认档')
if not all(a.strip() for a in (prediction,why,observation,limit_of_claim)): todo.append('写全预测、依据、观察与边界')
if code.startswith('C') and used_demo: todo.append('补完 student 函数，重启并运行全部单元')
print('导出目录',out.resolve())
print('仍需处理',todo if todo else '基本字段已齐，请人工检查本题专属证据、引用及论文')
