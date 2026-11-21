from pathlib import Path
import json, zipfile
import numpy as np, pandas as pd, joblib
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, roc_auc_score, precision_score, recall_score, confusion_matrix, brier_score_loss, log_loss
from sklearn.inspection import permutation_importance
ROOT=Path(__file__).resolve().parent; SOURCE=Path('/mnt/data/internship_success_dataset_v4_clean.csv'); SEED=20261112

def clean(v): return str(v).replace('–','-').replace('—','-').strip()
def num(s): return pd.to_numeric(s,errors='coerce').fillna(0).to_numpy(float)
def mapped(s,m,name):
    z=s.map(lambda x:m.get(clean(x)))
    if z.isna().any(): raise ValueError(f'Unmapped {name}: {s[z.isna()].value_counts().to_dict()}')
    return z.to_numpy(float)
def cp_map(x):
    s=clean(x).lower(); return 3 if 'advanced' in s else 2 if 'intermediate' in s else 1 if 'beginner' in s else 0
def github_map(x):
    s=clean(x).lower(); return 3 if any(k in s for k in ['regular commits','open-source','deployed']) else 2 if '2-4' in s else 1 if 'assignments' in s else 0
def prior_map(x):
    s=clean(x).lower(); return 2 if 'paid technical' in s else 1 if any(k in s for k in ['unpaid','training','research']) else 0
def por_map(x):
    s=clean(x).lower(); return 2 if any(k in s for k in ['core coordinator','team lead']) else 1 if 'member' in s else 0
def complexity_map(x):
    s=clean(x).lower(); return 4 if 'level 4' in s else 3 if 'level 3' in s else 2 if 'level 2' in s else 1 if 'level 1' in s else 0

def main():
    df=pd.read_csv(SOURCE,keep_default_na=False); prev=float(df.Internship_Success.astype(int).mean())
    cp=df['Highest Contest Rating / Competitive Programming Level'].map(cp_map).to_numpy(float)/3
    gh=df['GitHub Activity & Version Control Usage'].map(github_map).to_numpy(float)/3
    prior=df['Prior Mini-Internship / Industrial Training / Research Internship'].map(prior_map).to_numpy(float)/2
    por=df['Position of Responsibility'].map(por_map).to_numpy(float)/2
    complexity=df['Highest Complexity Level of Your Best Project'].map(complexity_map).to_numpy(float)/4
    cgpa=np.clip((num(df.CGPA)-5)/5,0,1)
    core=np.clip((num(df['Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)'])-1)/4,0,1)
    hack=mapped(df['Number of Hackathons or Coding Competitions Participated In'],{'0':0,'1-2':2,'3-5':4,'6+':6},'hackathons')/6
    wins=mapped(df['Hackathon / Technical Competition Wins or Finalist Finishes'],{'0':0,'1':1,'2 or more':2},'wins')/2
    projects=mapped(df['Number of Completed Technical Projects on Resume'],{'0':0,'1':1,'2':2,'3':3,'4+':4},'projects')/4
    # Critical fix: `3+` is encoded as 3 (lower bound), not NaN -> 0.
    cert_count=mapped(df['Number of Relevant Technical Certifications Completed'],{'0':0,'1':1,'2':2,'3+':3},'certifications')
    cert=np.clip(cert_count/4,0,1)
    mock=mapped(df['Number of Mock Interviews Taken'],{'0':0,'1-2':1.5,'3-5':4,'6+':6},'mock interviews')/6
    english=np.clip((num(df['English Communication & Technical Explanation Confidence'])-1)/4,0,1)
    aptitude=np.clip((num(df['Quantitative Aptitude & Logical Reasoning Preparedness'])-1)/4,0,1)
    backlogs=mapped(df['Active Backlogs'],{'0':0,'1':1,'2':2,'3 or more':3},'backlogs')/4
    score=(.85*cgpa+1.05*core+.42*cp+.48*hack+.38*wins+.62*gh+.72*projects+.78*complexity+.12*cert+.48*prior+.22*mock+.62*english+.58*aptitude+.08*por-.72*backlogs+.28*(core*projects)+.22*(english*aptitude)+.20*(gh*complexity))
    sigmoid=lambda a:1/(1+np.exp(-np.clip(a,-30,30)))
    lo,hi=-8,8
    for _ in range(100):
        mid=(lo+hi)/2
        if sigmoid(score+mid).mean()<prev: lo=mid
        else: hi=mid
    intercept=(lo+hi)/2; pgen=sigmoid(score+intercept)
    y=np.random.default_rng(SEED).binomial(1,pgen)
    out=df.drop(columns=['Internship_Success']).copy()
    for c in out.select_dtypes(include='object').columns: out[c]=out[c].map(clean)
    out['Internship_Success']=y
    out.to_csv(ROOT/'internship_success_dataset_v9_corrected.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame([{'category':k,'mapped_count':v,'normalized_score':v/4,'mapping_rule':'3+ treated as lower-bound count of 3'} for k,v in {'0':0,'1':1,'2':2,'3+':3}.items()]).to_csv(ROOT/'certification_mapping_audit.csv',index=False)
    X=out.drop(columns='Internship_Success'); Y=out.Internship_Success
    cats=X.select_dtypes(include='object').columns.tolist(); nums=X.select_dtypes(exclude='object').columns.tolist()
    prep=ColumnTransformer([('num',Pipeline([('imp',SimpleImputer(strategy='median')),('scale',StandardScaler())]),nums),('cat',Pipeline([('imp',SimpleImputer(strategy='most_frequent')),('ohe',OneHotEncoder(handle_unknown='ignore',min_frequency=50))]),cats)])
    Xtr,Xte,ytr,yte=train_test_split(X,Y,test_size=.2,random_state=42,stratify=Y)
    # Model selection: CV on 6,000 randomly selected training rows only.
    rng=np.random.default_rng(SEED); ix=rng.choice(len(Xtr),min(6000,len(Xtr)),replace=False); Xcv=Xtr.iloc[ix]; ycv=ytr.iloc[ix]
    candidates=[]; cv=StratifiedKFold(n_splits=3,shuffle=True,random_state=SEED); rows=[]
    for C in [.1,1,10]:
        est=Pipeline([('prep',prep),('lr',LogisticRegression(C=C,max_iter=500))]); scores=cross_validate(est,Xcv,ycv,cv=cv,scoring={'accuracy':'accuracy','balanced_accuracy':'balanced_accuracy','macro_f1':'f1_macro','roc_auc':'roc_auc'},n_jobs=1)
        rows.append({'model':f'LogisticRegression_C={C}',**{m+'_mean':float(np.mean(scores['test_'+m])) for m in ['accuracy','balanced_accuracy','macro_f1','roc_auc']},**{m+'_std':float(np.std(scores['test_'+m],ddof=1)) for m in ['accuracy','balanced_accuracy','macro_f1','roc_auc']}}); candidates.append((C,est))
    cvdf=pd.DataFrame(rows).sort_values('roc_auc_mean',ascending=False); cvdf.to_csv(ROOT/'training_cv_model_comparison.csv',index=False)
    bestC=float(cvdf.iloc[0]['model'].split('=')[1]); model=Pipeline([('prep',prep),('lr',LogisticRegression(C=bestC,max_iter=500))])
    # Final model uses the full training partition; the held-out test remains untouched.
    fit_ix=np.arange(len(Xtr))
    model.fit(Xtr,ytr); p=model.predict_proba(Xte)[:,1]; pred=(p>=.5).astype(int)
    cm=confusion_matrix(yte,pred).tolist()
    metrics={'selected_model':f'LogisticRegression_C={bestC}','threshold':.5,'training_fit_rows':len(fit_ix),'test_rows':len(Xte),'accuracy':accuracy_score(yte,pred),'balanced_accuracy':balanced_accuracy_score(yte,pred),'macro_f1':f1_score(yte,pred,average='macro'),'roc_auc':roc_auc_score(yte,p),'precision_success':precision_score(yte,pred,zero_division=0),'recall_success':recall_score(yte,pred,zero_division=0),'brier_score':brier_score_loss(yte,p),'log_loss':log_loss(yte,p),'confusion_matrix_labels_0_1':cm,'synthetic_success_prevalence':float(Y.mean()),'source_v4_success_prevalence':prev,'caveat':'Synthetic labels; metrics measure learnability of simulation, not real internship outcomes.'}
    pd.DataFrame([metrics]).to_csv(ROOT/'heldout_test_metrics.csv',index=False); (ROOT/'heldout_test_metrics.json').write_text(json.dumps(metrics,indent=2)); joblib.dump(model,ROOT/'internship_success_model_v9.joblib')
    bins=pd.qcut(pd.Series(p),q=10,duplicates='drop'); cal=pd.DataFrame({'p':p,'y':yte.to_numpy(),'bin':bins.astype(str)}).groupby('bin',observed=True).agg(n=('y','size'),mean_predicted=('p','mean'),observed_rate=('y','mean')).reset_index(); cal.to_csv(ROOT/'test_calibration_bins.csv',index=False)
    meta=Xte[['Department','Primary Target Roles','Graduation Year']].copy(); meta['actual']=yte.to_numpy(); meta['pred']=pred; meta['prob']=p
    for col,file in [('Department','department_subgroup_metrics.csv'),('Primary Target Roles','role_subgroup_metrics.csv'),('Graduation Year','graduation_year_subgroup_metrics.csv')]:
        meta.groupby(col).agg(n=('actual','size'),observed_success_rate=('actual','mean'),predicted_success_rate=('pred','mean'),mean_predicted_probability=('prob','mean')).reset_index().to_csv(ROOT/file,index=False)
    # Lightweight permutation importance on 1,000 held-out rows, one repeat.
    ii=np.random.default_rng(SEED).choice(len(Xte),min(1000,len(Xte)),replace=False); pi=permutation_importance(model,Xte.iloc[ii],yte.iloc[ii],n_repeats=1,random_state=SEED,scoring='roc_auc',n_jobs=1)
    pd.DataFrame({'feature':X.columns,'importance_mean':pi.importances_mean,'importance_std':pi.importances_std}).sort_values('importance_mean',ascending=False).to_csv(ROOT/'permutation_importance.csv',index=False)
    # Category target rates are descriptive only.
    rates=[]
    for col in cats:
        for value,g in out.groupby(col): rates.append({'feature':col,'category':str(value),'n':len(g),'synthetic_success_rate':g.Internship_Success.mean()})
    pd.DataFrame(rates).to_csv(ROOT/'categorical_success_rates.csv',index=False)
    summary={'version':'v9','source':'unchanged v4 clean dataset','rows':len(out),'predictors':len(X.columns),'seed':SEED,'certification_fix':'3+ -> count 3 -> normalized 0.75; no coercion to zero','same_v6_weights_retained':True,'target_prevalence_calibrated_to_v4':prev,'cv':'3-fold stratified CV on 6,000-row sample from training partition; LR C=0.1,1,10','final_fit':'selected Logistic Regression fit on full training partition; test split untouched','test_split':'20% stratified, random_state=42','metrics':metrics,'limitations':['Synthetic labels only; no real-world validity.','Weights are assumptions, not employer-estimated effects.','Department, role and graduation year are not direct terms in the label formula.','Subgroup statistics are descriptive and should not be treated as fairness certification.']}
    (ROOT/'v9_experiment_summary.json').write_text(json.dumps(summary,indent=2))
    (ROOT/'README.md').write_text('''# v9 corrected synthetic dataset and model evaluation\n\n- Generated from unchanged v4 source; earlier versions are preserved.\n- Fixed certification mapping: `3+` maps to conservative lower-bound count 3 (normalized 0.75), not zero.\n- All category mappings are exhaustive and unexpected categories stop generation.\n- Retains v6 weights to isolate the correction; target intercept calibrated to v4 target prevalence.\n- 3-fold CV compares Logistic Regression C=0.1, 1, 10 on a reproducible 6,000-row sample from training only.\n- Best LR is fitted on the full 59,999-row training partition; held-out 15,000 rows are not used for selection.\n- Outputs include model, test metrics, calibration, subgroup summaries, permutation importance and mapping audit.\n\n**Critical:** Labels are synthetic. Metrics only measure recovery of assumed simulation patterns, not real-world internship prediction. Obtain verified student outcomes before any real deployment claim.\n''')
    z=ROOT/'Internship_Success_v9_Corrected_Dataset_and_Model_Package.zip'
    with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as f:
        for file in ROOT.iterdir():
            if file.is_file() and file.name!=z.name: f.write(file,file.name)
    print(json.dumps({'cv':cvdf.to_dict('records'),'metrics':metrics,'package':str(z)},indent=2))
if __name__=='__main__': main()
