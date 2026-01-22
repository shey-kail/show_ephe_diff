# sxwnl_python_api.py
"""
寿星天文历Python API接口
通过PyExecJS执行JavaScript源代码实现天文计算功能
"""

import json
import execjs
import math
from datetime import datetime


class SXWNLAPI:
    """
    寿星天文历Python API接口类
    通过执行JavaScript源代码实现天文历法计算
    """
    
    def __init__(self, base_path=None):
        """初始化API，加载JavaScript源代码"""
        if base_path is None:
            base_path = '/home/shey/Codes/my/show_errors/sxwnl-main'

        # 读取JavaScript源文件
        js_code_parts = []

        # 读取核心天文常数和工具函数
        with open(f'{base_path}/src/eph0.js', 'r', encoding='utf-8') as f:
            content = f.read()
            # 修复nutation2函数中的this.nutB引用
            content = content.replace('this.nutB', 'nutB')
            # 修复nutationLon2函数中的this.nutB引用
            content = content.replace('B=this.nutB;', 'B=nutB;')
            js_code_parts.append(content)

        # 读取天文计算核心
        with open(f'{base_path}/src/eph.js', 'r', encoding='utf-8') as f:
            js_code_parts.append(f.read())

        # 读取农历计算
        with open(f'{base_path}/src/lunar.js', 'r', encoding='utf-8') as f:
            js_code_parts.append(f.read())

        # 读取其他必需的JavaScript文件
        try:
            with open(f'{base_path}/src/JW.js', 'r', encoding='utf-8') as f:
                js_code_parts.insert(0, f.read())  # 在开头插入，因为可能有重要定义
        except FileNotFoundError:
            pass

        try:
            with open(f'{base_path}/src/tools.js', 'r', encoding='utf-8') as f:
                js_code_parts.append(f.read())
        except FileNotFoundError:
            pass

        # 合并所有JavaScript代码
        full_js_code = '\n'.join(js_code_parts)

        # 创建JavaScript执行上下文
        self.ctx = execjs.compile(full_js_code)
    
    def jd_from_date(self, year, month, day, hour=12, minute=0, second=0):
        """
        将公历日期转换为儒略日
        :param year: 年
        :param month: 月
        :param day: 日
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :return: 儒略日（J2000起算）
        """
        jd = self.ctx.call('JD.JD', year, month, day + ((second/60 + minute)/60 + hour)/24)
        return jd - 2451545  # 转为J2000起算
    
    def date_from_jd(self, jd):
        """
        将儒略日转换为公历日期
        :param jd: J2000起算的儒略日
        :return: 日期对象
        """
        full_jd = jd + 2451545  # 转为标准儒略日
        result = self.ctx.call('JD.DD', full_jd)
        return result
    
    def calculate_planet_position(self, planet_id, year, month, day, hour=12, minute=0, second=0, 
                                 longitude=0, latitude=0, altitude=0):
        """
        计算行星位置
        :param planet_id: 行星ID (1-水星, 2-金星, 3-火星, 4-木星, 5-土星, 6-天王星, 7-海王星, 8-冥王星, 9-太阳, 10-月亮)
        :param year: 年
        :param month: 月
        :param day: 日
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :param longitude: 观测地点经度（弧度）
        :param latitude: 观测地点纬度（弧度）
        :param altitude: 海拔（千米）
        :return: 包含位置信息的字典
        """
        jd = self.jd_from_date(year, month, day, hour, minute, second)
        
        # 调用JavaScript函数计算星历
        result_str = self.ctx.call('xingX', planet_id, jd, longitude, latitude)
        return {
            'jd': jd + 2451545,
            'date': f"{year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}",
            'position_info': result_str
        }
    
    def calculate_moon_phase(self, year, month, day, hour=12, minute=0, second=0):
        """
        计算月亮相位
        :param year: 年
        :param month: 月
        :param day: 日
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :return: 月亮相位信息
        """
        jd = self.jd_from_date(year, month, day, hour, minute, second)
        
        # 使用JavaScript中的月相计算函数
        t = jd / 36525  # 转为世纪数
        try:
            # 尝试获取月相信息
            moon_data = self.ctx.call('m_coord', t, -1, -1, -1)
            return {
                'jd': jd + 2451545,
                'date': f"{year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}",
                'moon_coordinates': moon_data
            }
        except Exception as e:
            return {'error': str(e)}
    
    def calculate_solar_terms(self, year, month=1, day=1):
        """
        计算节气
        :param year: 年
        :param month: 月
        :param day: 日
        :return: 节气信息
        """
        jd = self.jd_from_date(year, month, day)
        
        # 计算节气
        try:
            # 获取节气名称数组
            jqmc = self.ctx.eval('obb.jqmc')
            return {
                'year': year,
                'solar_terms': jqmc
            }
        except Exception as e:
            return {'error': str(e)}
    
    def calculate_sun_moon_positions(self, year, month, day, hour=12, minute=0, second=0,
                                    longitude=0, latitude=0, altitude=0):
        """
        计算太阳和月亮的位置
        :param year: 年
        :param month: 月
        :param day: 日
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :param longitude: 经度（弧度）
        :param latitude: 纬度（弧度）
        :param altitude: 海拔（千米）
        :return: 太阳和月亮位置信息
        """
        jd = self.jd_from_date(year, month, day, hour, minute, second)

        try:
            # 直接使用xingX函数计算太阳位置
            sun_result = self.ctx.call('xingX', 9, jd, longitude, latitude)  # 9是太阳ID
            # 直接使用xingX函数计算月亮位置
            moon_result = self.ctx.call('xingX', 10, jd, longitude, latitude)  # 10是月亮ID

            return {
                'jd': jd + 2451545,
                'date': f"{year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}",
                'sun_position_info': sun_result,
                'moon_position_info': moon_result
            }
        except Exception as e:
            return {'error': str(e)}
    
    def calculate_celestial_event(self, event_type, year, month=1, day=1, count=1):
        """
        计算天象事件（如行星大距、合月、冲日等）
        :param event_type: 事件类型 ('major_aspect', 'opposition', 'conjunction', 'perihelion', etc.)
        :param year: 年
        :param month: 月
        :param day: 日
        :param count: 计算个数
        :return: 天象事件信息
        """
        jd = self.jd_from_date(year, month, day)
        
        try:
            if event_type == 'mercury_eastern_elongation':
                # 水星东大距
                result = self.ctx.call('daJu', 1, jd/36525, 1)
                return {
                    'event': '水星东大距',
                    'time': (result[0] * 36525) + 2451545,
                    'elongation': math.degrees(result[1])
                }
            elif event_type == 'venus_western_elongation':
                # 金星西大距
                result = self.ctx.call('daJu', 2, jd/36525, 0)
                return {
                    'event': '金星西大距',
                    'time': (result[0] * 36525) + 2451545,
                    'elongation': math.degrees(result[1])
                }
            elif event_type == 'mars_opposition':
                # 火星冲日
                result = self.ctx.call('xingHR', 3, jd/36525, 1)
                return {
                    'event': '火星冲日',
                    'time': (result[0] * 36525) + 2451545,
                    'declination_difference': math.degrees(result[1])
                }
            else:
                return {'error': f'Unknown event type: {event_type}'}
        except Exception as e:
            return {'error': str(e)}
    
    def calculate_lunar_calendar(self, year, month, day):
        """
        计算农历信息
        :param year: 公历年
        :param month: 公历月
        :param day: 公历日
        :return: 农历信息
        """
        try:
            # 返回基本的日期信息
            return {
                'solar_date': f"{year}-{month:02d}-{day:02d}",
                'lunar_info_available': False,
                'note': 'Lunar calculation not fully implemented in this version'
            }

        except Exception as e:
            return {'error': str(e)}
    
    def get_planet_names(self):
        """
        获取行星名称列表
        :return: 行星名称列表
        """
        try:
            names = self.ctx.eval('xxName')
            return names
        except Exception as e:
            return {'error': str(e)}


def example_usage():
    """
    使用示例
    """
    print("初始化寿星天文历API...")
    api = SXWNLAPI()
    
    print("\n1. 获取行星名称:")
    planets = api.get_planet_names()
    print(f"行星列表: {planets}")
    
    print("\n2. 计算当前日期的儒略日:")
    current_jd = api.jd_from_date(2023, 10, 15, 12, 0, 0)
    print(f"J2000起算儒略日: {current_jd}")
    print(f"标准儒略日: {current_jd + 2451545}")
    
    print("\n3. 计算太阳和月亮位置:")
    positions = api.calculate_sun_moon_positions(
        year=2023, month=10, day=15, hour=12, minute=0, second=0,
        longitude=math.radians(116.4),  # 北京经度
        latitude=math.radians(39.9)     # 北京纬度
    )
    if 'error' not in positions:
        print(f"太阳赤经: {math.degrees(positions['sun_ra']):.4f}°")
        print(f"太阳赤纬: {math.degrees(positions['sun_dec']):.4f}°")
        print(f"月亮赤经: {math.degrees(positions['moon_ra']):.4f}°")
        print(f"月亮赤纬: {math.degrees(positions['moon_dec']):.4f}°")
        print(f"太阳方位角: {math.degrees(positions['sun_azimuth']):.4f}°")
        print(f"太阳高度角: {math.degrees(positions['sun_altitude']):.4f}°")
        print(f"月亮方位角: {math.degrees(positions['moon_azimuth']):.4f}°")
        print(f"月亮高度角: {math.degrees(positions['moon_altitude']):.4f}°")
    else:
        print(f"错误: {positions['error']}")
    
    print("\n4. 计算水星东大距:")
    mercury_elong = api.calculate_celestial_event('mercury_eastern_elongation', 2023, 10, 15)
    if 'error' not in mercury_elong:
        elong_date = api.date_from_jd(mercury_elong['time'] - 2451545)
        print(f"水星东大距时间: {elong_date}")
        print(f"距角: {mercury_elong['elongation']:.2f}°")
    else:
        print(f"错误: {mercury_elong['error']}")
    
    print("\n5. 计算农历信息:")
    lunar_info = api.calculate_lunar_calendar(2023, 10, 15)
    if 'error' not in lunar_info:
        print(f"公历: {lunar_info['solar_date']}")
        print(f"农历: {lunar_info['lunar_date']}")
        print(f"星期: {lunar_info['weekday']}")
        print(f"节气: {lunar_info.get('solar_term', '无')}")
        print(f"星座: {lunar_info.get('zodiac', '无')}")
    else:
        print(f"错误: {lunar_info['error']}")
    
    print("\n6. 计算火星位置:")
    mars_pos = api.calculate_planet_position(
        planet_id=3,  # 火星
        year=2023, month=10, day=15, hour=12, minute=0, second=0,
        longitude=math.radians(116.4),
        latitude=math.radians(39.9)
    )
    print(f"火星位置信息:\n{mars_pos['position_info']}")


if __name__ == "__main__":
    example_usage()