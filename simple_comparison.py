#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
占星学专用：比较寿星天文历和瑞士星历表在占星学应用中的精度差异
按要求的格式输出
"""

import sys
import os
import math
import swisseph as swe

# 添加寿星天文历模块路径
sys.path.append('/home/shey/Codes/my/show_errors/sxwnl-main')

# 导入寿星天文历API
from sx_api_examples import SXWNLAPI

class AstrologyComparisonSimple:
    """
    占星学专用比较类 - 简化输出格式
    """
    
    def __init__(self):
        """
        初始化两个天文历表的API
        """
        print("正在初始化占星学精度比较系统...")
        self.sxwnl_api = SXWNLAPI(base_path='/home/shey/Codes/my/show_errors/sxwnl-main')
        swe.set_ephe_path('/home/shey/Codes/my/show_errors/ephe')
        print("✓ 系统初始化完成")
    
    def normalize_longitude(self, lon):
        """
        将经度标准化到0-360度范围
        """
        while lon < 0:
            lon += 360
        while lon >= 360:
            lon -= 360
        return lon
    
    def parse_dms_to_degrees(self, dms_str):
        """
        将度分秒格式转换为十进制度
        """
        import re
        
        # 匹配度分秒格式，例如: "210°28'30.06" 或 "  8°31'17.14"（注意引号可能被转义）
        # 使用更灵活的模式来处理可能的转义字符
        pattern = r'([NSEW])?\s*([+-]?\d{1,3})°\s*(\d{1,2})\'\s*([\d.]+)[""]?'
        match = re.search(pattern, dms_str)
        
        if match:
            direction = match.group(1)
            degrees = int(match.group(2))
            minutes = int(match.group(3))
            seconds = float(match.group(4))
            
            decimal_degrees = degrees + minutes/60.0 + seconds/3600.0
            
            # 如果有方向标记或原字符串包含负号
            if direction in ['S', 'W'] or '-' in dms_str:
                decimal_degrees = -decimal_degrees
                
            return decimal_degrees
        else:
            # 如果上面的模式不匹配，尝试更宽松的模式
            pattern = r'([NSEW])?\s*([+-]?\s*\d{1,3})°\s*(\d{1,2})\'\s*([+-]?\d*\.?\d+)[""]?'
            match = re.search(pattern, dms_str)
            if match:
                direction = match.group(1)
                degrees_text = match.group(2).strip().replace(' ', '')
                if degrees_text:
                    degrees = int(degrees_text)
                else:
                    return float('nan')
                minutes = int(match.group(3))
                seconds = float(match.group(4))
                
                decimal_degrees = degrees + minutes/60.0 + seconds/3600.0
                
                if direction in ['S', 'W'] or '-' in dms_str:
                    decimal_degrees = -decimal_degrees
                    
                return decimal_degrees
            else:
                # 如果还是无法解析，返回NaN
                return float('nan')
    
    def parse_sx_position(self, position_info):
        """
        解析寿星天文历的位置信息
        """
        import re
        
        # 提取视黄经（占星学最关心的黄道坐标）
        lon_match = re.search(r'视黄经\s+([NSEW]?\s*[\d\s°\'\"]+)', position_info)
        if lon_match:
            lon_str = lon_match.group(1).strip()
            lon = self.parse_dms_to_degrees(lon_str)
        else:
            # 对于太阳，可能只有"黄经一"，但这通常是0度，不是实际位置
            lon = float('nan')
        
        # 提取视黄纬
        lat_match = re.search(r'视黄纬\s+([NSEW]?\s*[-\d\s°\'\"]+)', position_info)
        if lat_match:
            lat_str = lat_match.group(1).strip()
            lat = self.parse_dms_to_degrees(lat_str)
        else:
            # 对于太阳，可能只有"黄纬一"
            lat = float('nan')
        
        # 提取距离（地心距）
        dist_match = re.search(r'地心距\s+([\d.]+)', position_info)
        if dist_match:
            dist = float(dist_match.group(1))
            # 如果距离很大（如公里单位），转换为AU
            if dist > 10:  # 假设大于10的值是公里单位
                dist = dist / 149597870.7  # 转换为AU
        else:
            # 尝试其他距离标识
            dist_match = re.search(r'(向径一|光行距|视距离)\s+([\d.]+)', position_info)
            if dist_match:
                dist = float(dist_match.group(2))
                if dist > 10:  # 假设大于10的值是公里单位
                    dist = dist / 149597870.7  # 转换为AU
            else:
                dist = float('nan')
        
        return lon, lat, dist
    
    def run_simple_comparison(self, year, month, day, hour=12, minute=0, second=0):
        """
        运行简化比较
        """
        print(f"\n占星学精度比较 - {year}年{month}月{day}日 {hour:02d}:{minute:02d}:{second:02d}")
        print("="*60)
        print(f"{'星体':<8} {'项目':<10} {'差异':<15}")
        print("-"*60)
        
        # 计算儒略日差异
        jd_swiss = swe.julday(year, month, day, hour + minute/60.0 + second/3600.0)
        jd_sx = self.sxwnl_api.jd_from_date(year, month, day, hour, minute, second)
        
        # 地球 - 儒略日
        jd_diff = jd_swiss - (jd_sx + 2451545)  # 转换为相同基准
        print(f"{'地球':<8} {'儒略':<10} {jd_diff:<15.8f}")
        
        # 定义占星学常用天体
        planets = {
            '太阳': (swe.SUN, 9),
            '月亮': (swe.MOON, 10),
            '水星': (swe.MERCURY, 1),
            '金星': (swe.VENUS, 2),
            '火星': (swe.MARS, 3),
            '木星': (swe.JUPITER, 4),
            '土星': (swe.SATURN, 5),
            '天王星': (swe.URANUS, 6),
            '海王星': (swe.NEPTUNE, 7),
            '冥王星': (swe.PLUTO, 8)
        }
        
        for name, (sw_id, sx_id) in planets.items():
            # 瑞士星历表计算
            sw_result = swe.calc_ut(jd_swiss, sw_id)
            sw_data, sw_flag = sw_result
            if len(sw_data) >= 3:
                sw_lon = self.normalize_longitude(sw_data[0])
                sw_lat = sw_data[1]
            else:
                sw_lon = sw_lat = float('nan')
            
            # 寿星天文历计算
            try:
                sx_result = self.sxwnl_api.calculate_planet_position(
                    planet_id=sx_id, 
                    year=year, 
                    month=month, 
                    day=day, 
                    hour=hour, 
                    minute=minute, 
                    second=second
                )
                sx_lon, sx_lat, sx_dist = self.parse_sx_position(sx_result['position_info'])
            except:
                sx_lon = sx_lat = float('nan')
            
            # 输出视黄经差异
            if not (math.isnan(sw_lon) or math.isnan(sx_lon)):
                lon_diff = sw_lon - sx_lon
                # 处理跨越0度经线的情况
                if lon_diff > 180:
                    lon_diff -= 360
                elif lon_diff < -180:
                    lon_diff += 360
                # 转换为弧秒
                lon_diff_arcsec = lon_diff * 3600
                print(f"{name:<8} {'视黄经':<10} {lon_diff_arcsec:<15.3f}")
            else:
                print(f"{name:<8} {'视黄经':<10} {'N/A':<15}")

            # 输出视黄纬差异
            if not (math.isnan(sw_lat) or math.isnan(sx_lat)):
                lat_diff = sw_lat - sx_lat
                # 转换为弧秒
                lat_diff_arcsec = lat_diff * 3600
                print(f"{name:<8} {'视黄纬':<10} {lat_diff_arcsec:<15.3f}")
            else:
                print(f"{name:<8} {'视黄纬':<10} {'N/A':<15}")


def run_comparison(year, month, day, hour=12, minute=0, second=0):
    """
    运行比较并返回结果
    """
    try:
        comparison = AstrologyComparisonSimple()
        # 直接运行比较并捕获输出
        import io
        import contextlib

        # 捕获输出
        f = io.StringIO()
        with contextlib.redirect_stdout(f):
            comparison.run_simple_comparison(year, month, day, hour, minute, second)

        output = f.getvalue()
        return parse_output(output)
    except Exception as e:
        print(f"程序执行出错: {str(e)}")
        import traceback
        traceback.print_exc()
        return {}

def parse_output(output):
    """
    解析输出，提取差异数据
    """
    lines = output.strip().split('\n')

    # 找到数据开始的行
    data_start = False
    differences = {}  # { (星体, 项目): [差异列表] }

    for line in lines:
        if '项目' in line and '差异' in line:  # 表头
            data_start = True
            continue
        if not data_start:
            continue
        if line.startswith('-') or line.startswith('='):
            continue
        if not line.strip():
            continue

        # 解析数据行
        parts = line.split()
        if len(parts) >= 3:
            # 重新分割，因为可能存在空格分隔的问题
            line_parts = line.split()
            if len(line_parts) >= 3:
                # 重建星体和项目名称
                star_name = line_parts[0]
                item_name = line_parts[1]

                # 找到差异值
                diff_value = None
                for part in reversed(line_parts):
                    try:
                        diff_value = float(part)
                        break
                    except ValueError:
                        continue

                if diff_value is not None:
                    key = (star_name, item_name)
                    if key not in differences:
                        differences[key] = []
                    differences[key].append(diff_value)

    return differences

def main():
    """
    主函数
    """
    import sys
    try:
        comparison = AstrologyComparisonSimple()
        # 检查命令行参数
        if len(sys.argv) >= 4:
            year = int(sys.argv[1])
            month = int(sys.argv[2])
            day = int(sys.argv[3])
            hour = int(sys.argv[4]) if len(sys.argv) > 4 else 12
            minute = int(sys.argv[5]) if len(sys.argv) > 5 else 0
            second = int(sys.argv[6]) if len(sys.argv) > 6 else 0
        else:
            # 默认日期：2023年10月15日中午12点
            year, month, day, hour, minute, second = 2023, 10, 15, 12, 0, 0

        comparison.run_simple_comparison(year, month, day, hour, minute, second)
    except Exception as e:
        print(f"程序执行出错: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()