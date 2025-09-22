#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
from bs4 import BeautifulSoup
import json
import time
import re
from urllib.parse import urljoin, urlparse
import os

class EracoComprehensiveScraper:
    def __init__(self):
        self.base_url = "https://www.eracochillers.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.scraped_data = {
            "company_info": {
                "name": "Eraco Chiller",
                "description": "Endüstriyel Soğutma Grupları",
                "website": "https://www.eracochillers.com/",
                "contact": {
                    "address": "Ziya Gökalp Mah. Süleyman Demirel Bulvarı Mall Of İstanbul The Office No:7 E Kat:17 D:136 Başakşehir / İSTANBUL",
                    "email": "info@eracochillers.com",
                    "phone": "+90 (212) 642 70 42"
                }
            },
            "products": [],
            "product_categories": [],
            "applications": []
        }
        
    def get_page_content(self, url, max_retries=3):
        """Sayfa içeriğini alır"""
        for attempt in range(max_retries):
            try:
                print(f"📄 Sayfa alınıyor: {url}")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.text
            except Exception as e:
                print(f"❌ Hata (deneme {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    return None
    
    def extract_product_info(self, soup, url):
        """Ürün sayfasından detaylı bilgileri çıkarır"""
        product_info = {
            "url": url,
            "title": "",
            "h1": "",
            "description": "",
            "content": "",
            "specifications": [],
            "features": [],
            "applications": [],
            "technical_data": {},
            "images": [],
            "documents": []
        }
        
        # Başlık bilgileri
        title_tag = soup.find('title')
        if title_tag:
            product_info["title"] = title_tag.get_text().strip()
        
        h1_tag = soup.find('h1')
        if h1_tag:
            product_info["h1"] = h1_tag.get_text().strip()
        
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            product_info["description"] = meta_desc.get('content', '').strip()
        
        # Ana içerik
        content_selectors = [
            '.product-content',
            '.content',
            '.main-content',
            'main',
            '.product-details',
            '.product-info'
        ]
        
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # Temiz metin içeriği
                content_text = content_elem.get_text(separator='\n', strip=True)
                if len(content_text) > 50:  # Yeterli içerik varsa
                    product_info["content"] = content_text
                    break
        
        # Teknik özellikler tablosu
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    if key and value:
                        product_info["technical_data"][key] = value
        
        # Liste öğeleri (özellikler, uygulamalar)
        lists = soup.find_all(['ul', 'ol'])
        for ul in lists:
            items = ul.find_all('li')
            for item in items:
                text = item.get_text(strip=True)
                if text and len(text) > 5:
                    # Uygulama alanları
                    if any(keyword in text.lower() for keyword in ['uygulama', 'kullanım', 'alan', 'sektör']):
                        product_info["applications"].append(text)
                    # Özellikler
                    elif any(keyword in text.lower() for keyword in ['özellik', 'avantaj', 'fayda', 'özellik']):
                        product_info["features"].append(text)
        
        # Resimler
        images = soup.find_all('img')
        for img in images:
            src = img.get('src')
            if src:
                full_url = urljoin(url, src)
                product_info["images"].append(full_url)
        
        # PDF ve dokümanlar
        links = soup.find_all('a', href=True)
        for link in links:
            href = link.get('href')
            if href and href.lower().endswith('.pdf'):
                full_url = urljoin(url, href)
                product_info["documents"].append({
                    "url": full_url,
                    "title": link.get_text(strip=True)
                })
        
        return product_info
    
    def scrape_product_category(self, category_url, category_name):
        """Ürün kategorisi sayfasını scrape eder"""
        print(f"\n🔍 Kategori scrape ediliyor: {category_name}")
        print(f"📄 URL: {category_url}")
        
        html_content = self.get_page_content(category_url)
        if not html_content:
            print(f"❌ Kategori sayfası alınamadı: {category_url}")
            return []
        
        soup = BeautifulSoup(html_content, 'html.parser')
        products = []
        
        # Ürün linklerini bul
        product_links = []
        
        # Farklı link seçicileri dene
        link_selectors = [
            'a[href*="/urunler/"]',
            '.product-item a',
            '.product-card a',
            '.product-link',
            'a[href*="serisi"]',
            'a[href*="series"]'
        ]
        
        for selector in link_selectors:
            links = soup.select(selector)
            for link in links:
                href = link.get('href')
                if href and '/urunler/' in href and href not in [l['href'] for l in product_links]:
                    full_url = urljoin(category_url, href)
                    title = link.get_text(strip=True)
                    if title and len(title) > 3:
                        product_links.append({
                            'url': full_url,
                            'title': title
                        })
        
        print(f"📦 {len(product_links)} ürün linki bulundu")
        
        # Her ürün sayfasını scrape et
        for i, product_link in enumerate(product_links, 1):
            print(f"\n📋 Ürün {i}/{len(product_links)}: {product_link['title']}")
            
            product_html = self.get_page_content(product_link['url'])
            if product_html:
                product_soup = BeautifulSoup(product_html, 'html.parser')
                product_info = self.extract_product_info(product_soup, product_link['url'])
                
                # Kategori bilgisini ekle
                product_info['category'] = category_name
                product_info['category_url'] = category_url
                
                products.append(product_info)
                print(f"✅ Ürün bilgileri alındı: {product_info.get('h1', product_info.get('title', 'Bilinmeyen'))}")
            else:
                print(f"❌ Ürün sayfası alınamadı: {product_link['url']}")
            
            # Rate limiting
            if i % 5 == 0:
                print("⏳ 2 saniye bekleniyor...")
                time.sleep(2)
            else:
                time.sleep(1)
        
        return products
    
    def scrape_all_products(self):
        """Tüm ürün kategorilerini scrape eder"""
        print("🚀 Eraco Chiller kapsamlı ürün scraping başlıyor...")
        
        # Ana ürün kategorileri
        categories = [
            {
                "name": "Hava Soğutmalı Chillerler & Isı Pompaları",
                "url": "https://www.eracochillers.com/urunler/hava-sogutmali-chillerler-isi-pompalari"
            },
            {
                "name": "Free Cooling Chillerler", 
                "url": "https://www.eracochillers.com/urunler/free-cooling-chillerler"
            },
            {
                "name": "Ayrık Tip Kondenserli Soğutma Grupları",
                "url": "https://www.eracochillers.com/urunler/ayrik-tip-kondenserli-sogutma-gruplari"
            },
            {
                "name": "Su Soğutmalı Chillerler",
                "url": "https://www.eracochillers.com/urunler/su-sogutmali-chillerler"
            },
            {
                "name": "Condensing Üniteler & Çok Amaçlı Ünite",
                "url": "https://www.eracochillers.com/urunler/condensing-uniteler-cok-amacli-unite"
            },
            {
                "name": "Santrifüj Yağsız Turbocor Chillerler",
                "url": "https://www.eracochillers.com/urunler/santrifuj-yagsiz-turbocor-chillerler"
            },
            {
                "name": "Kuru Soğutucular",
                "url": "https://www.eracochillers.com/urunler/kuru-sogutucular"
            },
            {
                "name": "Özel Üniteler",
                "url": "https://www.eracochillers.com/urunler/ozel-uniteler"
            }
        ]
        
        all_products = []
        
        for category in categories:
            try:
                products = self.scrape_product_category(category['url'], category['name'])
                all_products.extend(products)
                
                # Kategori bilgisini kaydet
                self.scraped_data["product_categories"].append({
                    "name": category['name'],
                    "url": category['url'],
                    "product_count": len(products)
                })
                
                print(f"✅ {category['name']}: {len(products)} ürün")
                
            except Exception as e:
                print(f"❌ Kategori hatası ({category['name']}): {e}")
                continue
        
        self.scraped_data["products"] = all_products
        
        print(f"\n🎉 Toplam {len(all_products)} ürün scrape edildi!")
        return all_products
    
    def save_data(self, filename="eraco_comprehensive_products.json"):
        """Verileri JSON dosyasına kaydeder"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.scraped_data, f, ensure_ascii=False, indent=2)
            print(f"💾 Veriler kaydedildi: {filename}")
            return True
        except Exception as e:
            print(f"❌ Kaydetme hatası: {e}")
            return False
    
    def run(self):
        """Ana scraping işlemini çalıştırır"""
        try:
            # Tüm ürünleri scrape et
            products = self.scrape_all_products()
            
            # Verileri kaydet
            if self.save_data():
                print(f"\n🎯 BAŞARILI!")
                print(f"📊 Toplam ürün sayısı: {len(products)}")
                print(f"📁 Dosya: eraco_comprehensive_products.json")
                
                # Özet bilgi
                categories = {}
                for product in products:
                    cat = product.get('category', 'Bilinmeyen')
                    categories[cat] = categories.get(cat, 0) + 1
                
                print(f"\n📋 Kategori dağılımı:")
                for cat, count in categories.items():
                    print(f"  • {cat}: {count} ürün")
                
                return True
            else:
                print("❌ Veri kaydetme başarısız!")
                return False
                
        except Exception as e:
            print(f"❌ Genel hata: {e}")
            return False

if __name__ == "__main__":
    scraper = EracoComprehensiveScraper()
    success = scraper.run()
    
    if success:
        print("\n🎉 Kapsamlı scraping tamamlandı!")
    else:
        print("\n❌ Scraping başarısız!")
