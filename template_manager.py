"""
Şablon yönetimi modülü
"""
import json
import aiofiles
from typing import Dict, List, Optional
from pathlib import Path


class TemplateManager:
    def __init__(self, templates_path: str):
        self.templates_path = Path(templates_path)
        self.templates: Dict = {}
        self._load_templates()

    def _load_templates(self):
        """Şablonları yükle"""
        try:
            with open(self.templates_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.templates = data.get('templates', [])
        except Exception as e:
            print(f"Şablon yükleme hatası: {e}")
            self.templates = []

    async def reload_templates(self):
        """Şablonları yeniden yükle"""
        try:
            async with aiofiles.open(self.templates_path, 'r', encoding='utf-8') as f:
                content = await f.read()
                data = json.loads(content)
                self.templates = data.get('templates', [])
                return True
        except Exception as e:
            print(f"Şablon yeniden yükleme hatası: {e}")
            return False

    def get_all_templates(self) -> List[Dict]:
        """Tüm şablonları getir"""
        return self.templates

    def get_template_by_id(self, template_id: int) -> Optional[Dict]:
        """ID'ye göre şablon getir"""
        for template in self.templates:
            if template.get('id') == template_id:
                return template
        return None

    def get_template_categories(self) -> List[str]:
        """Tüm kategorileri getir"""
        categories = set()
        for template in self.templates:
            category = template.get('category', 'other')
            categories.add(category)
        return sorted(list(categories))

    def get_templates_by_category(self, category: str) -> List[Dict]:
        """Kategoriye göre şablonları getir"""
        return [t for t in self.templates if t.get('category') == category]

    def get_variants(self, template_id: int) -> List[Dict]:
        """Şablon varyantlarını getir"""
        template = self.get_template_by_id(template_id)
        if template:
            return template.get('variants', [])
        return []

    def get_variant_by_id(self, template_id: int, variant_id: int) -> Optional[Dict]:
        """Varyant getir"""
        variants = self.get_variants(template_id)
        for variant in variants:
            if variant.get('variant_id') == variant_id:
                return variant
        return None

    def render_template(self, template_id: int, variant_id: int, variables: Dict[str, str]) -> Optional[str]:
        """Şablonu değişkenlerle render et"""
        variant = self.get_variant_by_id(template_id, variant_id)
        if not variant:
            return None

        message = variant.get('message', '')
        
        # Değişkenleri değiştir
        for key, value in variables.items():
            message = message.replace(f'{{{{{key}}}}}', str(value))
        
        return message

