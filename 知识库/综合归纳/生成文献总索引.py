from pathlib import Path
from collections import defaultdict
import re, json
import fitz
import pandas as pd

root=Path('.')
out=root/'知识库'/'综合归纳'
out.mkdir(parents=True, exist_ok=True)
records=[]

def norm_title(s):
    s=str(s or '')
    s=re.sub(r'[\\/:*?"<>|_—–\-－—\s]+','',s)
    s=re.sub(r'[（(].*?[）)]','',s)
    return s.lower()

def split_name(path):
    stem=path.stem
    if '_' in stem:
        title, author=stem.rsplit('_',1)
        return title, author
    return stem,''

def pdf_meta(path):
    if not Path(path).exists():
        return '', ''
    try:
        doc=fitz.open(path)
        pages=doc.page_count
        text=''
        for i in range(min(3, doc.page_count)):
            text += doc[i].get_text('text')[:3000] + '\n'
        doc.close()
        return pages, re.sub(r'\s+',' ',text).strip()[:1200]
    except Exception as exc:
        return '', f'PDF读取失败：{type(exc).__name__}: {exc}'

keywords={
'HUL与层积理论':['HUL','城市历史景观','历史性城镇景观','历史城市景观','层积','锚固','historic urban landscape','layering','historic landscape'],
'价值识别与评价':['价值','评价','评估','significance','values','assessment','完整性','真实性','话语','感知','social media'],
'调查制图与文化绘图':['调查','识别','制图','绘图','文化绘图','mapping','survey','georef','基线','GIS','公众参与','PPGIS'],
'城市形态/地块/肌理':['形态','地块','肌理','类型','平面格局','地界','门牌','morphology','plot','fabric','typology','urban form'],
'历史地图与演变还原':['历史地图','演变','演进','变迁','还原','转译','地图术','historical map','change'],
'适应性再利用与微更新':['微更新','适应性','再利用','再生','活化','有机更新','城市针灸','adaptive reuse','regeneration','reuse','urban acupuncture'],
'公共空间/社区/行为需求':['公共空间','社区','行为','适老化','日常','场所依恋','可供性','社区营造','participation','community','public space','behaviour','affordance'],
'治理/产权/实施机制':['产权','治理','机制','业主','总师制','自主更新','行动者网络','governance','property','implementation','stakeholder'],
'设计转译/方案生成':['设计策略','设计方法','转译','导控','导则','一张图','空间句法','TRIZ','DMD','design','intervention','guideline'],
'遗产影响评价/保护原则':['宪章','指南','影响评估','预防性','保护原则','Burra','Venice','Recommendation','Charter','HIA','impact assessment','conservation'],
'工业遗产/乡土遗产':['工业遗产','后工业','乡土','vernacular','industrial heritage','rural','earthen']
}

def classify(title, core=''):
    text=(str(title)+' '+str(core)).lower()
    hits=[]
    for theme, words in keywords.items():
        if any(word.lower() in text for word in words):
            hits.append(theme)
    return '；'.join(hits[:3]) if hits else '综合历史地段更新'

step_rules=[
('定问题和范围',['范围','单元','管理单元','街坊','街区','site','framework']),
('调查今天的场地',['调查','场地','公共空间','行为','现状','survey','mapping','制图','绘图','感知','可供性']),
('还原有据的历史状态',['历史地图','还原','层积','演变','演进','变迁','历史景观','historic','mapping']),
('比较前后变化',['演变','变迁','比较','肌理','地块','形态','change','morphology','plot']),
('解释关系和当前问题',['机制','关系','网络','句法','话语','问题','network','syntax']),
('确定维护与改善目标',['价值','评估','评价','完整性','真实性','适应性','values','significance','assessment']),
('辨认目标成立的条件',['条件','产权','治理','主体','社区','参与','机制','governance','community','property']),
('编写可以落图的设计要求',['导则','导控','策略','转译','一张图','guideline','design strategy','translation']),
('画备选并合成整体方案',['设计','方案','针灸','再生','再利用','活化','微更新','design','reuse','regeneration']),
('比较、修改和深化',['后评价','使用后评价','影响评估','反馈','优化','assessment','evaluation','impact'])]

def map_steps(title, core=''):
    text=str(title)+' '+str(core)
    ans=[]
    for step, words in step_rules:
        if any(word.lower() in text.lower() for word in words):
            ans.append(step)
    return '；'.join(ans[:4]) if ans else '待精读后分配'

def use_layer(title, theme, core=''):
    text=(str(title)+' '+str(theme)+' '+str(core)).lower()
    if any(w in text for w in ['宪章','charter','recommendation','指南','getty','理论','hul','historic urban landscape','层积','锚固','moudon','urban morphology']):
        return 'A 理论与规范底本'
    if any(w in text for w in ['方法','评估','评价','识别','制图','mapping','调查','分析','类型','形态','转译','survey','assessment']):
        return 'B 方法工具与分析框架'
    if any(w in text for w in ['策略','设计','微更新','再生','再利用','活化','导控','导则','方案','design','reuse','regeneration']):
        return 'C 设计转译与干预参照'
    if any(w in text for w in ['社区','参与','产权','治理','行为','主体','机制','community','governance','property']):
        return 'D 主体机制与实施条件'
    if any(w in text for w in ['案例','以','视角下','研究','实践','example','case']):
        return 'E 案例与经验证据'
    return 'F 综述背景与待分配材料'

def add_record(**kw):
    aliases={'题名':'title','作者':'author','年份':'year','文献类型':'literature_type','全文状态':'full_text','本地路径':'local','页数':'pages','DOI':'doi','核心用途':'core','使用建议':'usage','文本抽样':'sample','语言':'language','来源集合':'source','记录性质':'record_type'}
    for cn,en in aliases.items():
        if not kw.get(cn) and kw.get(en):
            kw[cn]=kw[en]
    theme=classify(kw.get('题名',''), kw.get('核心用途',''))
    layer=use_layer(kw.get('题名',''), theme, kw.get('核心用途',''))
    steps=map_steps(kw.get('题名',''), kw.get('核心用途',''))
    if layer.startswith(('A','B')):
        advice='优先精读，提炼操作步骤、指标、图示、判断规则和适用边界。'
    elif layer.startswith('C'):
        advice='重点抽取分析结论如何转化为设计要求、空间策略和可检查图纸。'
    elif layer.startswith('D'):
        advice='用于补齐产权、主体协商、治理流程和方案成立条件。'
    elif layer.startswith('E'):
        advice='作为案例证据使用，先核清情境差异，不直接套用外地结论。'
    else:
        advice='先作为综述和背景储备，正式引用前核读原文页码。'
    records.append({
        '语言':kw.get('语言',''), '来源集合':kw.get('来源集合',''), '记录性质':kw.get('记录性质','题录/全文记录'),
        '题名':kw.get('题名',''), '作者':kw.get('作者',''), '年份':kw.get('年份',''), '文献类型':kw.get('文献类型',''),
        '全文状态':kw.get('全文状态',''), '本地路径':str(kw.get('本地路径','') or ''), '页数':kw.get('页数',''), 'DOI':kw.get('DOI',''),
        '研究主题分类':theme, '方法用途分层':layer, '十步流程对应':steps,
        '核心用途':kw.get('核心用途') or '待根据全文摘要、目录和结论补录；当前先依据题名和来源集合做初筛。',
        '使用建议':kw.get('使用建议') or advice, '去重键':norm_title(kw.get('题名','')), '文本抽样':kw.get('文本抽样','')
    })

# 1. 中文四个方向全文
for p in sorted((root/'知识库'/'全文').rglob('*.pdf')):
    title, author=split_name(p)
    pages, sample=pdf_meta(p)
    add_record(language='中文', source=p.parent.name, record_type='中文全文PDF', title=title, author=author,
               literature_type='中文学位论文/期刊论文/会议论文全文', full_text='已有PDF', local=p, pages=pages, sample=sample)

# 2. 外网题录和全文
foreign=pd.read_csv(root/'知识库'/'外网文献'/'外网文献最终索引.csv')
for _,r in foreign.iterrows():
    local=''
    if pd.notna(r.get('本地PDF')) and str(r.get('本地PDF')).strip():
        local=root/'知识库'/'外网文献'/str(r['本地PDF'])
        pages, sample=pdf_meta(local)
        status='已有PDF'
    else:
        pages, sample, status=r.get('页数',''), r.get('摘要或核心内容',''), '未取得有效PDF，保留题录和核心内容'
    add_record(language='外文', source='外网文献', record_type='外文题录/全文记录', title=r.get('题名',''), author=r.get('作者',''),
               year=r.get('年份',''), literature_type=r.get('期刊/出版方',''), full_text=status, local=local, pages=pages,
               doi=r.get('DOI',''), core=r.get('摘要或核心内容',''), sample=sample)

# 3. 前三章已核读题录
prior=pd.read_csv(root/'知识库'/'已有来源核读记录.csv')
for _,r in prior.iterrows():
    add_record(language='中英混合/原典', source='前三章已核读来源', record_type='论文已引用或已核读题录', title=r['文献'],
               literature_type='宪章/指南/报告/论文/工具文档/项目文件', full_text='已核读，全文状态见来源与核读范围',
               core=r.get('核读范围',''), usage='沿用既有核读页码；正式引用时优先关联到本地全文或官方来源。', sample=r.get('来源',''))

# 4. 前三章关键原文PDF（已复制进仓库）
for p in sorted((root/'知识库'/'前三章关键原文').glob('*.pdf')):
    pages, sample=pdf_meta(p)
    add_record(language='中英关键原文', source='前三章关键原文PDF', record_type='前三章关键原文PDF', title=p.stem,
               literature_type='关键原文PDF', full_text='已有PDF，已纳入GitHub仓库', local=p, pages=pages, sample=sample)

# 显式文献身份组：保留不同版本/题录/全文记录，但归并为同一研究对象
identity_aliases={
'IDENTITY-HUL-RECOMMENDATION':['Recommendation on the Historic Urban Landscape','HUL指南2016'],
'IDENTITY-BURRA':['Burra Charter','布拉宪章2013'],
'IDENTITY-VENICE':['Venice Charter','威尼斯宪章1964'],
'IDENTITY-FRAYLING':['Research in Art and Design','Frayling1993'],
'IDENTITY-FREDHEIM':['The significance of values','FredheimKhalaf2016','10.1080/13527258.2016.1171247'],
'IDENTITY-GETTY-VALUES':['Assessing the Values of Cultural Heritage','Getty2002','MASON R. Assessing values','LOW S M. Anthropological-ethnographic'],
'IDENTITY-MOUDON':['Moudon1997','Moudon1997_UrbanMorphology'],
'IDENTITY-LIU-YIFEI':['刘祎绯','认知与保护城市历史景观'],
'IDENTITY-CHANG-QING':['常青2016'],
'IDENTITY-WANG-JIANGUO':['王建国2022'],
'IDENTITY-LI-HEPING-2020':['李和平付鹏2020'],
'IDENTITY-CAO-LI-2019':['曹永茂李和平2019'],
'IDENTITY-ZHANG-JINYU':['张瑾渝等2025'],
'IDENTITY-XIAO-JING':['肖竞曹珂2016'],
'IDENTITY-WU-LIANGYONG':['吴良镛1991'],
'IDENTITY-RUAN-YISAN':['阮仪三孙萌2001'],
'IDENTITY-MYLOS':['Rethinking Local Heritage Through Networked Perspectives','10.4995/heritage2025.2025.19279']
}

def identity_for(rec):
    blob=' '.join(str(rec.get(k,'')) for k in ['题名','DOI','本地路径']).lower()
    for ident, aliases in identity_aliases.items():
        if any(a.lower() in blob for a in aliases):
            return ident
    return 'WORK-'+__import__('hashlib').md5(rec['去重键'].encode('utf-8')).hexdigest()[:16].upper()

for r in records:
    r['文献身份组']=identity_for(r)

for i,r in enumerate(records,1):
    r['总库编号']=f'L{i:04d}'

groups=defaultdict(list)
for r in records:
    groups[r['文献身份组']].append(r['总库编号'])
for r in records:
    r['同文献/版本关联编号']='；'.join(groups[r['文献身份组']]) if len(groups[r['文献身份组']])>1 else ''

cols=['总库编号','文献身份组','语言','来源集合','记录性质','题名','作者','年份','文献类型','全文状态','本地路径','页数','DOI','研究主题分类','方法用途分层','十步流程对应','核心用途','使用建议','同文献/版本关联编号','去重键','文本抽样']
df=pd.DataFrame(records)[cols]
df.to_csv(out/'文献总索引.csv',index=False,encoding='utf-8-sig')
with open(out/'文献总索引.json','w',encoding='utf-8') as f:
    json.dump(records,f,ensure_ascii=False,indent=2)

# 统计表
stats=[]
for dim in ['来源集合','语言','全文状态','方法用途分层','研究主题分类','十步流程对应']:
    for key,val in df[dim].astype(str).value_counts().items():
        stats.append({'统计维度':dim,'项目':key,'数量':int(val)})
pd.DataFrame(stats).to_csv(out/'文献数量统计.csv',index=False,encoding='utf-8-sig')
pd.crosstab(df['研究主题分类'].str.split('；').str[0], df['来源集合']).to_csv(out/'主题方向交叉统计.csv',encoding='utf-8-sig')
no_pdf=df[df['全文状态'].str.contains('未取得有效PDF',na=False)]
no_pdf[['总库编号','题名','作者','年份','DOI','全文状态','核心用途']].to_csv(out/'未取得全文条目.csv',index=False,encoding='utf-8-sig')

priority_titles=[
'认知与保护城市历史景观','城市历史景观（HUL）视角下的历史地段场地调查','基于层积规律分析的历史街区适应性保护','基于层积价值分析的古城景观设计',
'基于地块的形态—类型分析框架','地块划分研究的源流','产权地块在传统居住街区形态解析','南京小西湖历史地段保护与再生中的形态类型学方法',
'基于历史景观特征评估','基于文化绘图的当代历史街区认知','基于价值延续的广州西关历史环境中的新设计策略','基于“一张图”的历史文化街区有机更新设计方法',
'基于历史信息空间转译的主题性景观设计','产权配置视角下城市历史街区更新的实现机制','公众参与社区微更新的实现途径','基于适应性的历史街区微更新',
'Assessing the Values of Cultural Heritage','The significance of values','Urban morphology, historic urban landscapes','Mapping historic urban landscape values',
'CULTURAL MAPPING AS A TOOL','Identifying Challenges and Solutions in Cultural Heritage Adaptive Reuse','The Way Forward with Historic Urban Landscape Approach'
]
pr=[]
for title in priority_titles:
    hit=df[df['题名'].str.contains(title,case=False,regex=False,na=False)].copy()
    if not hit.empty:
        pr.append(hit.iloc[0])
priority=pd.DataFrame(pr)[['总库编号','来源集合','题名','作者','方法用途分层','十步流程对应','全文状态','本地路径']].drop_duplicates(subset=['题名'])
priority.insert(0,'精读优先级',range(1,len(priority)+1))
priority.to_csv(out/'优先精读清单.csv',index=False,encoding='utf-8-sig')
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
export_df=df.copy()
for col in export_df.select_dtypes(include=['object']).columns:
    export_df[col]=export_df[col].map(lambda x: ILLEGAL_CHARACTERS_RE.sub('', str(x)) if pd.notna(x) else x)
with pd.ExcelWriter(out/'文献知识库总索引与归纳.xlsx', engine='openpyxl') as writer:
    export_df.to_excel(writer,index=False,sheet_name='总索引')
    pd.DataFrame(stats).to_excel(writer,index=False,sheet_name='数量统计')
    pd.read_csv(out/'主题方向交叉统计.csv').apply(lambda col: col.map(lambda x: ILLEGAL_CHARACTERS_RE.sub('', str(x)) if isinstance(x,str) else x)).to_excel(writer,index=False,sheet_name='主题交叉')
    priority.apply(lambda col: col.map(lambda x: ILLEGAL_CHARACTERS_RE.sub('', str(x)) if isinstance(x,str) else x)).to_excel(writer,index=False,sheet_name='优先精读')
    no_pdf.apply(lambda col: col.map(lambda x: ILLEGAL_CHARACTERS_RE.sub('', str(x)) if isinstance(x,str) else x)).to_excel(writer,index=False,sheet_name='未取得全文')

print('索引记录数',len(df))
print('唯一文献身份数',df['文献身份组'].nunique())
print('物理PDF数',len(list((root/'知识库'/'全文').rglob('*.pdf')))+len(list((root/'知识库'/'外网文献'/'pdf_final').glob('*.pdf')))+len(list((root/'知识库'/'前三章关键原文').glob('*.pdf'))))
print(df.groupby(['来源集合','全文状态']).size().to_string())
