"""Patterns for distinguishing Meta template operations from analytics requests."""

import re

_META_TEMPLATE_OPERATION = re.compile(
    r"\b(?:reverse[- ]?engineer(?:ing)?|save|create|list|show|browse|view|get|"
    r"update|rename|delete|remove|read[- ]?back|reuse)\b.{0,80}"
    r"\btemplates?\b|"
    r"\btemplates?\b.{0,80}\b(?:reverse[- ]?engineer(?:ing)?|save|create|"
    r"list|show|browse|view|get|update|rename|delete|remove|read[- ]?back|"
    r"reuse)\b|"
    r"(?:逆向|保存|创建|列出|展示|浏览|查看|获取|更新|重命名|删除|"
    r"回读|复用).{0,40}模板|"
    r"模板.{0,40}(?:列表|清单|逆向|保存|创建|列出|展示|浏览|查看|"
    r"获取|更新|重命名|删除|回读|复用)",
    re.IGNORECASE,
)
_META_TEMPLATE_ANALYTICS = re.compile(
    r"\b(?:usage|performance|spend|roas|roi|cpa|cpc|cpm|ctr|"
    r"insights?|metrics?|trend|report|dashboard|chart|analysis|"
    r"last\s+(?:week|month|quarter|year))\b|"
    r"消耗|花费|表现|成效|趋势|报告|洞察|看板|图表|分析|上周|上月|"
    r"去年",
    re.IGNORECASE,
)
_META_TEMPLATE_ANALYTICS_SIGNAL = re.compile(
    r"\b(?:usage|performance|spend|roas|roi|cpa|cpc|cpm|ctr|"
    r"insights?|metrics?|trend|report|dashboard|chart|analysis)\b|"
    r"消耗|花费|表现|成效|趋势|报告|洞察|看板|图表|分析",
    re.IGNORECASE,
)
_META_TEMPLATE_ANALYTICS_NOUN = re.compile(
    r"\b(?:comparisons?|breakdowns?|benchmarks?)\b|"
    r"比较|对比|拆分|基准",
    re.IGNORECASE,
)
_META_TEMPLATE_ANALYTICS_WINDOW = re.compile(
    r"\b(?:today|yesterday|"
    r"(?:this|last|previous)\s+(?:day|week|month|quarter|year)|"
    r"(?:day|week|month|quarter|year)[ -]to[ -]date|"
    r"(?:mtd|qtd|ytd)|"
    r"(?:past|previous)\s+[0-9]{1,3}\s+(?:days?|weeks?|months?)|"
    r"[0-9]{4}-[0-9]{2}-[0-9]{2})\b|"
    r"今天|昨天|本周|本月|本季度|今年|上周|上月|上季度|去年|"
    r"过去[0-9]{1,3}(?:天|周|个月)",
    re.IGNORECASE,
)

_META_TEMPLATE_TOPIC = re.compile(
    r"\btemplates?\b|模板",
    re.IGNORECASE,
)
_META_TEMPLATE_LIFECYCLE_VERB = re.compile(
    r"\b(?:reverse[- ]?engineer(?:ing)?|read[- ]?back|save|create|list|"
    r"show|browse|view|get|open|change|update|rename|delete|remove|copy|"
    r"reuse|launch)\b|"
    r"逆向|回读|保存|创建|列出|展示|浏览|查看|获取|打开|更新|重命名|"
    r"修改|删除|移除|复制|复用|投放",
    re.IGNORECASE,
)
_META_TEMPLATE_UNAMBIGUOUS_LIFECYCLE_VERB = re.compile(
    r"\b(?:reverse[- ]?engineer(?:ing)?|read[- ]?back|change|update|"
    r"rename|delete|remove|copy|reuse|launch)\b|"
    r"逆向|回读|修改|更新|重命名|删除|移除|复制|复用|投放",
    re.IGNORECASE,
)
_META_TEMPLATE_TOKEN = re.compile(r"\btemplates?\b|模板", re.IGNORECASE)
_META_TEMPLATE_ANALYTICS_CONTAINER = re.compile(
    r"\b(?:reports?|dashboards?|charts?|campaigns?|ad\s*sets?|ads?|data|"
    r"results?|tables?|summar(?:y|ies)|analysis|insights?|metrics?)\b|"
    r"报告|看板|图表|广告系列|广告组|广告|数据|结果|表格|摘要|分析|"
    r"洞察|指标",
    re.IGNORECASE,
)
_META_TEMPLATE_RELATIONAL_CONTAINER = re.compile(
    r"\b(?:reports?|dashboards?|charts?|campaigns|data|results?|tables?|"
    r"summar(?:y|ies)|analysis|insights?|metrics?)\b|"
    r"报告|看板|图表|广告系列|数据|结果|表格|摘要|分析|洞察|指标",
    re.IGNORECASE,
)
_META_TEMPLATE_DIRECT_OBJECT_BLOCKER = re.compile(
    r"\b(?:about|by|for|from|on|of|with|under|across|between|versus|"
    r"showing|covering|comparing|containing|using|matching|based\s+on|"
    r"grouped\s+by|filtered\s+by|broken\s+down\s+by|linked\s+to|"
    r"associated\s+with)\b|"
    r"关于|对于|按照|基于|显示|包含|关联|跨",
    re.IGNORECASE,
)
_META_TEMPLATE_POSSESSIVE_OF = re.compile(
    r"\b(?:one|any|some|all|each|either|neither|none)\s+of\s+"
    r"(?:my|our|your|the|these|those|saved|archived)\b",
    re.IGNORECASE,
)
_META_TEMPLATE_POST_QUALIFIER = re.compile(
    r"^\s+[^.!?;:,\n]{0,80}?\b(?:for|from|in|on|within)\s+"
    r"(?:meta|facebook|fb|脸书)\b|"
    r"^\s*[^。！？；：，\n]{0,40}?在\s*"
    r"(?:meta|facebook|fb|脸书)\b",
    re.IGNORECASE,
)
_NON_AD_TEMPLATE_MODIFIER = re.compile(
    r"\b(?:email|document|design|html|message|newsletter|notion)\b",
    re.IGNORECASE,
)
_META_TEMPLATE_LEADING_QUALIFIER = re.compile(
    r"(?:(?:in|on|for|within|using)\s+)?"
    r"(?:meta|facebook|fb)(?:\s+ads?)?\s*[,:\-]?\s*$|"
    r"(?:(?:in|on|for|within|using)\s+)?"
    r"(?:meta|facebook|fb)(?:\s+ads?)?\s*[,:\-]\s*"
    r"(?:(?:please|kindly|now|just)\s+|"
    r"(?:can|could|would|will)\s+you\s+|"
    r"go\s+ahead\s+and\s+)+$|"
    r"脸书(?:广告)?\s*[,:\-]?\s*$|"
    r"脸书(?:广告)?\s*[,:\-]\s*(?:请|麻烦|现在)\s*$",
    re.IGNORECASE,
)

_META_TEMPLATE_CONFIGURATION_SUFFIX = re.compile(
    r"^\s+(?:for|with|using|based\s+on)\b.{0,80}\bsettings?\b|"
    r"^\s*(?:用于|使用|基于).{0,40}设置",
    re.IGNORECASE,
)
_META_TEMPLATE_RELATIVE_MARKER = re.compile(
    r"\b(?:that|which|whose|where|summari[sz]ing|visuali[sz]ing|showing|"
    r"covering|comparing|containing|matching|grouping|filtering|listing|"
    r"detailing|presenting|displaying|enumerating|itemi[sz]ing|charting|"
    r"plotting|ranking|sorting|outlining|measuring|examining|"
    r"including|featuring|comprising|incorporating|highlighting|"
    r"analy[sz]ing|describing|reporting|aggregating|segmenting|"
    r"breaking\s+down)\b|"
    r"用于|显示|描述|汇总|总结|比较|分析",
    re.IGNORECASE,
)
_META_TEMPLATE_GROUPING_RELATION = re.compile(
    r"\b(?:grouped|filtered|sorted|split|segmented|aggregated|"
    r"broken\s+down)\s+by\b.{0,100}\btemplates?\b|"
    r"\b(?:campaigns?|ad\s*sets?|ads?)\b.{0,60}\bby\s+templates?\b|"
    r"\b(?:campaigns?|ad\s*sets?|ads?)\b.{0,60}\bbased\s+on\s+templates?\b|"
    r"\b(?:campaigns?|ad\s*sets?|ads?)\b.{0,60}\b"
    r"(?:with(?:out)?|using|containing|matching|including|featuring|"
    r"linked\s+to|associated\s+with)\s+templates?\b|"
    r"按(?:照)?模板(?:分组|筛选|排序|拆分|细分|汇总)|"
    r"(?:广告系列|广告组|广告).{0,20}按(?:照)?模板",
    re.IGNORECASE,
)
_META_TEMPLATE_ANALYTICS_COMPOUND_SUFFIX = re.compile(
    r"^\s+(?i:usage|performance|spend|roas|roi|cpa|cpc|cpm|ctr|"
    r"insights?|metrics?|trend)\b.{0,60}\b"
    r"reports?\b|"
    r"^\s*(?:使用|表现|成效|消耗|花费|趋势|洞察|指标).{0,30}"
    r"报告"
)
_META_TEMPLATE_ANALYTICS_VISUAL_SUFFIX = re.compile(
    r"^\s+(?:usage|performance|spend|roas|roi|cpa|cpc|cpm|ctr|"
    r"insights?|metrics?|trend)\b.{0,60}\b"
    r"(?:dashboards?|charts?|analysis)\b|"
    r"^\s*(?:使用|表现|成效|消耗|花费|趋势|洞察|指标).{0,30}"
    r"(?:看板|图表|分析)",
    re.IGNORECASE,
)
_META_TEMPLATE_ANALYTICS_RELATION_SUFFIX = re.compile(
    r"^\s+(?:usage|performance|spend|roas|roi|cpa|cpc|cpm|ctr|"
    r"insights?|metrics?|trend)\b.{0,60}\b(?:by|per|across|over)\s+"
    r"(?:reports?|dashboards?|charts?|campaigns?|ad\s*sets?|ads?|data|"
    r"results?|tables?|summar(?:y|ies)|analysis|insights?|metrics?)\b|"
    r"^\s*(?:使用|表现|成效|消耗|花费|趋势|洞察|指标).{0,30}"
    r"(?:按|按照|每).{0,20}(?:报告|看板|图表|广告系列|广告组|广告|数据|"
    r"结果|表格|摘要|分析|洞察|指标)",
    re.IGNORECASE,
)
_META_TEMPLATE_ANALYTICS_NOUN_SUFFIX = re.compile(
    r"^\s+(?:(?:usage|performance|spend|roas|roi|cpa|cpc|cpm|ctr|"
    r"insights?|metrics?|trend)\s+)?"
    r"(?:comparisons?|breakdowns?|benchmarks?)"
    r"(?:\s+(?:reports?|dashboards?|charts?|analysis))?"
    r"(?:\s+(?:by|per|across|between|over|of|for|versus)\b"
    r"[^.!?;:,\n]{0,60})?\s*$|"
    r"^\s*(?:(?:使用|表现|成效|消耗|花费|趋势|洞察|指标)\s*)?"
    r"(?:比较|对比|拆分|基准)(?:报告|看板|图表|分析)?\s*$",
    re.IGNORECASE,
)
_META_TEMPLATE_TERMINAL_ANALYTICS_SUFFIX = re.compile(
    r"^\s*(?:'(?:s)?\s+)?"
    r"(?:usage|performance|spend|roas|roi|cpa|cpc|cpm|ctr|"
    r"insights?|metrics?|trend)"
    r"(?:\s+(?:(?:and|&)\s+)?(?:usage|performance|spend|roas|roi|"
    r"cpa|cpc|cpm|ctr|insights?|metrics?|trend))*\s*$|"
    r"^\s*(?:使用|表现|成效|消耗|花费|趋势|洞察|指标)"
    r"(?:和|与|及)?(?:使用|表现|成效|消耗|花费|趋势|洞察|指标)*\s*$",
    re.IGNORECASE,
)
_META_TEMPLATE_GENERIC_ANALYTICS_SUFFIX = re.compile(
    r"^\s+(?:reports?|dashboards?|charts?|analysis)\b|"
    r"^\s*(?:报告|看板|图表|分析)\b",
    re.IGNORECASE,
)
_META_TEMPLATE_TITLE_CASE_SUFFIX = re.compile(
    r"^\s+[A-Z][A-Za-z0-9_-]*"
)

_ACTION_COORDINATOR = re.compile(
    r"\b(?:and(?:\s+(?:then|also))?|then|plus|but|while|whereas)\b|[&+]",
    re.IGNORECASE,
)
_COORDINATED_ACTION_START = re.compile(
    r"^\s*(?:then\s+|also\s+)?(?:run|show|list|open|view|browse|get|"
    r"create|save|change|update|rename|delete|remove|copy|reuse|launch|"
    r"analy[sz]e|inspect|summari[sz]e|compare|calculate|pause|activate)\b|"
    r"^\s*(?:然后|同时)?(?:运行|展示|列出|打开|查看|浏览|获取|创建|"
    r"保存|修改|更新|重命名|删除|移除|复制|复用|投放|分析|比较|"
    r"暂停|开启)",
    re.IGNORECASE,
)
_DIRECT_OBJECT_COORDINATOR = re.compile(
    r"(?:\b(?:and|plus|but)\b|[&+])\s*"
    r"(?:then\s+|also\s+)?"
    r"(?:(?:the|an?|my|our|your|this|that|these|those)\b|"
    r"(?:email|document|design|html|message|newsletter|notion)\b)",
    re.IGNORECASE,
)
_COMPOUND_TEMPLATE_MODIFIER = re.compile(
    r"^\s+(?:"
    r"archived|saved|research|performance|marketing|campaign|report|"
    r"obsolete|draft|active|paused|latest|recent|testing|tracking|"
    r"configuration|builder"
    r")\b",
    re.IGNORECASE,
)
_META_TEMPLATE_NAMING = re.compile(
    r"\b(?:named|called|tagged)\b|名为|名称|标签",
    re.IGNORECASE,
)
