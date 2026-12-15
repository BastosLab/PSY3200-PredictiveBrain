import json,statistics as st,math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=json.load(open('../results/D.json'))
N=['low','medium','high']; X=[0,1,2]
plt.rcParams.update({'font.family':'Helvetica','font.size':15,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':17,'axes.titlesize':18})
def sem(v): return st.stdev(v)/math.sqrt(len(v)) if len(v)>1 else 0
def ms(v): return st.mean(v),sem(v)
C={'face':'#2f6fd0','ball':'#d9822b','none':'#2e9e6b','match':'#1f8a9e','conf':'#c0453a','follow':'#8a5cd1','rt':'#c94f7c'}
def save(fig,name): fig.tight_layout(); fig.savefig(name,dpi=200); plt.close(fig)
# Fig1 accuracy by noise x label
fig,ax=plt.subplots(figsize=(7.2,3.3))
for i,(l,nm) in enumerate([('face','Face note'),('ball','Ball note'),('none','No note')]):
    m=[];e=[]
    for n in N:
        v=[r['pct_correct'] for r in D['per'] if r['block_label']==l and r['noise_level']==n and not r['pct_correct_out']]
        a,b=ms(v);m.append(a);e.append(b)
        ax.scatter([X[N.index(n)]+(i-1)*.12]*len(v),v,s=14,color=C[l],alpha=.3)
    ax.errorbar([x+(i-1)*.12 for x in X],m,yerr=e,color=C[l],marker='o',lw=2.5,capsize=5,label=nm)
ax.axhline(50,ls='--',color='#999');ax.text(2.35,51,'chance',color='#777',ha='right',fontsize=13)
ax.set_xticks(X);ax.set_xticklabels(['Low','Medium','High']);ax.set_ylim(0,100)
ax.set_xlabel('Noise level');ax.set_ylabel('Correct answers (%)');ax.legend(frameon=False,loc='lower left')
save(fig,'fig1.png')
# Fig2 RT
fig,ax=plt.subplots(figsize=(7.2,3.3))
for i,(l,nm) in enumerate([('face','Face note'),('ball','Ball note'),('none','No note')]):
    m=[];e=[]
    for n in N:
        v=[r['mean_rt'] for r in D['per'] if r['block_label']==l and r['noise_level']==n and not r['mean_rt_out']]
        a,b=ms(v);m.append(a);e.append(b)
        ax.scatter([X[N.index(n)]+(i-1)*.12]*len(v),v,s=14,color=C[l],alpha=.3)
    ax.errorbar([x+(i-1)*.12 for x in X],m,yerr=e,color=C[l],marker='o',lw=2.5,capsize=5,label=nm)
ax.set_xticks(X);ax.set_xticklabels(['Low','Medium','High']);ax.set_ylim(200,500)
ax.set_xlabel('Noise level');ax.set_ylabel('Reaction time (ms)');ax.legend(frameon=False,loc='upper left')
save(fig,'fig2.png')
# Fig3 match vs conflict
fig,ax=plt.subplots(figsize=(7.2,3.3))
for k,key,nm,s in [('match','match_pct','Sound matches picture',-1),('conf','conflict_pct','Sound conflicts with picture',1)]:
    m=[];e=[]
    for n in N:
        v=[r[key] for r in D['cong_per'] if r['noise_level']==n]
        a,b=ms(v);m.append(a);e.append(b)
        ax.scatter([X[N.index(n)]+s*.06]*len(v),v,s=14,color=C[k],alpha=.3)
    ax.errorbar([x+s*.06 for x in X],m,yerr=e,color=C[k],marker='o',lw=2.5,capsize=5,label=nm)
ax.axhline(50,ls='--',color='#999')
ax.set_xticks(X);ax.set_xticklabels(['Low','Medium','High']);ax.set_ylim(0,100)
ax.set_xlabel('Noise level');ax.set_ylabel('Correct answers (%)');ax.legend(frameon=False,loc='lower left')
save(fig,'fig3.png')
# Fig4 noise only
fig,ax=plt.subplots(figsize=(7.2,3.3))
m=[];e=[]
for n in N:
    v=[r['followed_pct'] for r in D['no_per'] if r['noise_level']==n and not r['followed_pct_out']]
    a,b=ms(v);m.append(a);e.append(b);ax.scatter([X[N.index(n)]]*len(v),v,s=14,color=C['follow'],alpha=.3)
ax.errorbar(X,m,yerr=e,color=C['follow'],marker='o',lw=2.5,capsize=5,label='Followed the sound (left)')
ax.axhline(50,ls='--',color='#999');ax.set_ylim(0,100);ax.set_ylabel('Followed the sound (%)')
ax.set_xticks(X);ax.set_xticklabels(['Low','Medium','High']);ax.set_xlabel('Noise level')
a2=ax.twinx();a2.spines['right'].set_visible(True)
m2=[];e2=[]
for n in N:
    v=[r['mean_rt'] for r in D['no_per'] if r['noise_level']==n and not r['mean_rt_out']]
    a,b=ms(v);m2.append(a);e2.append(b)
a2.errorbar(X,m2,yerr=e2,color=C['rt'],marker='s',lw=2.5,capsize=5,label='Reaction time (right)')
a2.set_ylim(200,500);a2.set_ylabel('Reaction time (ms)')
h=ax.get_legend_handles_labels();h2=a2.get_legend_handles_labels()
ax.legend(h[0]+h2[0],h[1]+h2[1],frameon=False,loc='lower left',fontsize=13)
save(fig,'fig4.png')
print([round(x,1) for x in m],[round(x) for x in m2])
