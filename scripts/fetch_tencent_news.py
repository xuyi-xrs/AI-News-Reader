import requests
import json
import os
from datetime import datetime
from typing import List, Dict
import time
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
import random
import sys

# 腾讯相关关键词
TENCENT_KEYWORDS = [
    'Tencent', '腾讯', 'WeChat', '微信', 'QQ',
    'Tencent Cloud', '腾讯云', 'Tencent Games', '腾讯游戏',
    'Honor of Kings', '王者荣耀', 'PUBG Mobile', '和平精英',
    'Tencent Music', '腾讯音乐', 'Tencent Video', '腾讯视频',
    'Tencent Holdings', '00700.HK', 'TCEHY'
]

# 相关行业关键词
INDUSTRY_KEYWORDS = [
    'gaming', 'game', '游戏', 'esports', '电竞',
    'social media', '社交媒体', 'messaging', '即时通讯',
    'cloud computing', '云计算', 'fintech', '金融科技',
    'digital payment', '数字支付', 'streaming', '流媒体',
    'AI', 'artificial intelligence', '人工智能',
    'metaverse', '元宇宙', 'VR', 'AR'
]

# 🌟 扩展后的 RSS 订阅源（新增了全球财经和国内科技财经源）
RSS_FEEDS = [
    # --- 原有科技源 ---
    {'url': 'https://feeds.bbci.co.uk/news/technology/rss.xml', 'source': 'BBC Technology', 'country': 'UK'},
    {'url': 'https://www.cnbc.com/id/19854910/device/rss/rss.html', 'source': 'CNBC Technology', 'country': 'USA'},
    
    # --- 新增：全球顶级财经源 ---
    {'url': 'https://finance.yahoo.com/news/rssindex', 'source': 'Yahoo Finance', 'country': 'USA'},
    {'url': 'http://feeds.marketwatch.com/marketwatch/topstories/', 'source': 'MarketWatch', 'country': 'USA'},
    {'url': 'https://www.cnbc.com/id/100003114/device/rss/rss.html', 'source': 'CNBC Top News', 'country': 'USA'},
    
    # --- 新增：国内权威财经/科技源 ---
    {'url': 'https://rss.sina.com.cn/finance/roll.xml', 'source': '新浪财经', 'country': 'China'},
    {'url': 'https://36kr.com/feed', 'source': '36氪', 'country': 'China'},
    {'url': 'https://rsshub.app/cls/telegraph', 'source': '财联社电报', 'country': 'China'},
    {'url': 'https://rsshub.app/wallstreetcn/live', 'source': '华尔街见闻', 'country': 'China'},
    {'url': 'https://rsshub.app/eastmoney/report/stock', 'source': '东方财富研报', 'country': 'China'},
]

def fetch_from_google_news_tencent() -> List[Dict]:
    """从 Google News 获取腾讯相关新闻"""
    news_list = []
    try:
        # 搜索腾讯相关新闻，扩大搜索词包含财务相关
        search_query = 'Tencent OR 腾讯 OR WeChat OR 微信 OR 00700.HK'
        url = f'https://news.google.com/rss/search?q={search_query}&hl=en-US&gl=US&ceid=US:en'
        
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=15)
        
        if response.status_code == 200:
            root = ET.fromstring(response.content)
            items = root.findall('.//item') # 使用 .// 防止命名空间问题
            
            for item in items[:50]:
                try:
                    title = item.find('title').text if item.find('title') is not None else ''
                    description = item.find('description').text if item.find('description') is not None else ''
                    link = item.find('link').text if item.find('link') is not None else ''
                    pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ''
                    
                    # 清理 HTML 标签
                    if description:
                        soup = BeautifulSoup(description, 'html.parser')
                        description = soup.get_text().strip()
                        
                    # 转换日期格式
                    try:
                        if pub_date:
                            # 兼容多种日期格式
                            pub_date_obj = datetime.strptime(pub_date, '%a, %d %b %Y %H:%M:%S %Z')
                            pub_date = pub_date_obj.isoformat()
                    except:
                        pub_date = datetime.now().isoformat()

                    news_item = {
                        'id': abs(hash(link)) % (10 ** 8),
                        'title': title,
                        'description': description[:300] if description else '',
                        'url': link,
                        'source': 'Google News',
                        'published_at': pub_date,
                        'category': categorize_tencent_news(title + ' ' + description),
                        'country': 'Global',
                        'image_url': get_placeholder_image(),
                        'fetched_at': datetime.now().isoformat(),
                        'relevance_score': calculate_relevance(title + ' ' + description)
                    }
                    news_list.append(news_item)
                except Exception as e:
                    continue
        print(f"从 Google News 获取到 {len(news_list)} 条腾讯相关新闻") 
    except Exception as e:
        print(f"获取 Google News 失败: {str(e)}")
    return news_list

def fetch_from_rss(feed_url: str, source: str, country: str) -> List[Dict]:
    """从 RSS 订阅源获取新闻并筛选腾讯/行业相关"""
    news_list = []
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(feed_url, headers=headers, timeout=15)
        
        if response.status_code == 200:
            root = ET.fromstring(response.content)
            items = root.findall('.//item')
            
            for item in items[:50]:
                try:
                    title = item.find('title').text if item.find('title') is not None else ''
                    description = item.find('description').text if item.find('description') is not None else ''
                    link = item.find('link').text if item.find('link') is not None else ''
                    pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ''
                    
                    # 计算相关性
                    text = title + ' ' + description
                    relevance = calculate_relevance(text)
                    
                    # 只保留相关性较高的新闻
                    if relevance < 1:
                        continue 
                        
                    # 清理 HTML 标签 
                    if description:
                        soup = BeautifulSoup(description, 'html.parser')
                        description = soup.get_text().strip() 
                        
                    # 转换日期格式 
                    try:
                        if pub_date:
                            pub_date_obj = datetime.strptime(pub_date, '%a, %d %b %Y %H:%M:%S %Z')
                            pub_date = pub_date_obj.isoformat()
                    except:
                        pub_date = datetime.now().isoformat()
                        
                    news_item = {
                        'id': abs(hash(link)) % (10 ** 8),
                        'title': title,
                        'description': description[:300] if description else '',
                        'url': link,
                        'source': source,
                        'published_at': pub_date,
                        'category': categorize_tencent_news(text),
                        'country': country,
                        'image_url': get_placeholder_image(),
                        'fetched_at': datetime.now().isoformat(),
                        'relevance_score': relevance
                    }
                    news_list.append(news_item)
                except Exception as inner_e:
                    continue
        print(f"从 {source} 获取到 {len(news_list)} 条相关新闻") 
    except Exception as e:
        print(f"获取 RSS 订阅源 {source} 失败: {str(e)}")
    return news_list

def calculate_relevance(text: str) -> int:
    """计算新闻与腾讯的相关性分数"""
    text_lower = text.lower()
    score = 0
    
    # 腾讯直接相关
    for keyword in TENCENT_KEYWORDS:
        if keyword.lower() in text_lower:
            score += 3
            
    # 行业相关
    for keyword in INDUSTRY_KEYWORDS:
        if keyword.lower() in text_lower:
            score += 1
            
    return score

def categorize_tencent_news(text: str) -> str:
    """根据文本内容分类腾讯相关新闻"""
    text_lower = text.lower()
    if any(word in text_lower for word in ['game', 'gaming', '游戏', 'esports', '电竞', 'honor of kings', 'pubg']):
        return '游戏业务'
    elif any(word in text_lower for word in ['wechat', '微信', 'qq', 'social', '社交', 'messaging']):
        return '社交平台'
    elif any(word in text_lower for word in ['cloud', '云计算', 'tencent cloud', '腾讯云']):
        return '云服务'
    elif any(word in text_lower for word in ['fintech', '金融科技', 'payment', '支付', 'wepay']):
        return '金融科技'
    elif any(word in text_lower for word in ['music', '音乐', 'video', '视频', 'streaming', '流媒体']):
        return '数字内容'
    elif any(word in text_lower for word in ['ai', 'artificial intelligence', '人工智能', 'machine learning']):
        return 'AI 技术'
    elif any(word in text_lower for word in ['stock', 'share', '股价', 'market cap', '市值', 'earnings', '财报']):
        return '股市表现'
    elif any(word in text_lower for word in ['regulation', '监管', 'policy', '政策', 'government', '政府']):
        return '政策监管'
    elif any(word in text_lower for word in ['metaverse', '元宇宙', 'vr', 'ar', 'virtual reality']):
        return '元宇宙'
    elif any(word in text_lower for word in ['investment', '投资', 'acquisition', '收购', 'partnership', '合作']):
        return '投资并购'
    else:
        return '综合动态' 

def get_placeholder_image() -> str:
    """获取占位图片"""
    images = [
        'https://zhiyan-ai-agent-with-1258344702.cos.ap-guangzhou.tencentcos.cn/with/c114dc3c-72a6-44d4-93a8-b97d0608ad58/image_1761210122_4_1.png',
        'https://zhiyan-ai-agent-with-1258344702.cos.ap-guangzhou.tencentcos.cn/with/5f2cdbe0-ff90-4dd6-847d-f845db12d841/image_1761210122_6_1.jpg',
        'https://zhiyan-ai-agent-with-1258344702.cos.ap-guangzhou.tencentcos.cn/with/d73313bb-1da1-4247-8ca6-de693c674018/image_1761210124_5_1.png',
        'https://zhiyan-ai-agent-with-1258344702.cos.ap-guangzhou.tencentcos.cn/with/e21eb98a-5751-440c-8dc6-b04471809fc8/image_1761210124_7_1.png'
    ]
    return random.choice(images)

def fetch_tencent_news() -> List[Dict]:
    """从多个来源获取腾讯相关新闻"""
    print("开始获取腾讯相关新闻...")
    all_news = []
    
    # 1. 从 Google News 获取
    print("\n[1/2] 从 Google News 获取腾讯新闻...")
    google_news = fetch_from_google_news_tencent()
    all_news.extend(google_news)
    time.sleep(2)
    
    # 2. 从 RSS 订阅源获取
    print("\n[2/2] 从 RSS 订阅源获取相关新闻...")
    for feed in RSS_FEEDS:
        try:
            rss_news = fetch_from_rss(feed['url'], feed['source'], feed['country'])
            all_news.extend(rss_news)
            time.sleep(1)
        except Exception as e:
            print(f"RSS 订阅源 {feed['source']} 失败: {str(e)}")
            continue

    # 去重 (基于 URL)
    seen_urls = set()
    unique_news = []
    for news in all_news:
        if news['url'] not in seen_urls:
            seen_urls.add(news['url'])
            unique_news.append(news)
            
    # 按相关性和发布时间排序
    unique_news.sort(key=lambda x: (x.get('relevance_score', 0), x['published_at']), reverse=True)
    
    print(f"\n总共获取 {len(unique_news)} 条去重后的腾讯相关新闻")
    return unique_news

def analyze_tencent_investment(news_list: List[Dict]) -> Dict:
    """分析腾讯投资建议"""
    print("\n开始腾讯投资分析...")
    try:
        # 尝试导入 AI 分析器
        sys.path.insert(0, os.path.dirname(__file__))
        from ai_analyzer import AINewsAnalyzer
        
        ai_provider = os.getenv('AI_PROVIDER', 'openrouter')
        print(f"尝试使用 {ai_provider} AI 服务进行腾讯投资分析...")
        analyzer = AINewsAnalyzer(ai_provider)
        
        if not analyzer.use_fallback:
            result = _ai_tencent_analysis(analyzer, news_list)
            if result:
                print(f"AI 分析完成: 温度={result['temperature_score']:.1f}°，评级={result['investment_advice']['overall_rating']}")
                return result
                
        print("使用基于规则的腾讯投资分析")
        return _fallback_tencent_analysis(news_list)
    except Exception as e:
        print(f"AI 分析失败: {str(e)}，使用备用分析方法")
        return _fallback_tencent_analysis(news_list)

def _ai_tencent_analysis(analyzer, news_list: List[Dict]) -> Dict:
    """使用 AI 进行腾讯投资分析"""
    news_summary = []
    for i, news in enumerate(news_list[:100], 1):
        news_summary.append(
            f"{i}. [{news.get('category', '')}] {news.get('title', '')}\n"
            f"来源: {news.get('source', '')}\n"
            f"摘要: {news.get('description', '')[:150]}\n"
        )
    news_text = "\n".join(news_summary)
    
    prompt = (
        "你是一位专业的股票分析师，专注于腾讯控股（00700.HK）的投资分析。请基于以下最新的腾讯相关新闻，进行深入分析并给出详细的投资建议。\n"
        "【腾讯相关新闻】\n"
        f"{news_text}\n"
        "【分析要求】\n"
        "请从以下维度进行专业分析：\n"
        "1. 投资温度评分（0-100分）\n"
        "2. 市场情绪（乐观/中性/谨慎）\n"
        "3. 投资评级（强烈看好/谨慎看好/中性观望/谨慎看空）\n"
        "4. 风险等级（低风险/中等风险/中高风险/高风险）\n"
        "5. 具体操作建议（建议增持/建议持有/建议观望/建议减持）\n"
        "6. 详细投资分析（至少300字）\n"
        "7. 关键投资机会（列出5-8个）\n"
        "8. 主要投资风险（列出3-5个）\n"
        "9. 具体行动建议（包含仓位配置、止盈止损点位等，列出5-7条）\n"
        "【输出格式】\n"
        "请严格按照以下JSON格式输出，不要包含任何其他多余的解释文字：\n"
        "{\n"
        "    \"temperature_score\": 75.8,\n"
        "    \"sentiment\": \"乐观\",\n"
        "    \"sentiment_emoji\": \"😊\",\n"
        "    \"investment_advice\": {\n"
        "        \"overall_rating\": \"强烈看好\",\n"
        "        \"risk_level\": \"中等风险\",\n"
        "        \"recommendation\": \"建议增持\",\n"
        "        \"detailed_analysis\": \"详细分析文本，至少300字...\",\n"
        "        \"key_opportunities\": [\"机会1\", \"机会2\"],\n"
        "        \"key_risks\": [\"风险1\", \"风险2\"],\n"
        "        \"action_items\": [\"行动1\", \"行动2\"]\n"
        "    },\n"
        "    \"key_factors\": [\n"
        "        {\"type\": \"positive\", \"category\": \"游戏业务\", \"title\": \"标题...\"},\n"
        "        {\"type\": \"negative\", \"category\": \"政策监管\", \"title\": \"标题...\"}\n"
        "    ],\n"
        "    \"positive_count\": 10,\n"
        "    \"negative_count\": 2,\n"
        "    \"neutral_count\": 0\n"
        "}\n"
    )
