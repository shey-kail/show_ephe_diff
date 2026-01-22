#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
时间范围抽样比较和统计程序
"""

import sys
import os
import statistics
import argparse
from multiprocessing import Pool
import math
import numpy as np
import pandas as pd
from astropy.time import Time

# 添加当前目录到路径
sys.path.append("/home/shey/Codes/my/show_errors")

# 导入simple_comparison模块
from simple_comparison import run_comparison


def process_single_date(date_tuple):
    """
    处理单个日期的比较
    参数: (year, month, day, hour, minute)
    返回: 差异字典
    """
    year, month, day, hour, minute = date_tuple
    print(f"正在处理样本: {year}-{month:02d}-{day:02d}")
    return run_comparison(year, month, day, hour, minute)


def iso_to_time(iso):
    if iso[0] != "-":
        [year, month, day] = iso.split("-")
        return Time(
            {"year": int(year), "month": int(month), "day": int(day)}, scale="utc"
        )
    else:
        [year, month, day] = iso[1:].split("-")
        return Time(
            {"year": -int(year), "month": int(month), "day": int(day)}, scale="utc"
        )


def iso_to_ymdhm(iso):
    date_part, hour_part = iso.split(" ")
    hour, minute, _ = hour_part.split(":")
    if date_part[0] != "-":
        year, month, day = date_part.split("-")
        return int(year), int(month), int(day), int(hour), int(minute)
    else:
        year, month, day = date_part[1:].split("-")
        return -int(year), int(month), int(day), int(hour), int(minute)


def sample_and_compare(
    start_date, end_date, sample_count, parallel=True, max_workers=None
):
    """
    在时间范围内按样本数进行抽样比较
    使用astropy.time处理日期，包括公元前日期
    将钟表时转换为力学时（TT）的儒略日范围，然后使用numpy进行抽样
    """
    print(f"开始时间范围抽样比较: {start_date} 到 {end_date}, 样本数: {sample_count}")

    # 使用astropy.time创建时间对象，处理公元前日期
    # 先将年月日转换为儒略日
    start_time_utc = iso_to_time(start_date)
    end_time_utc = iso_to_time(end_date)

    # 如果start_date的第一个字符为“-”，则代表公元前，否则就是公元或者公元后
    # 转换为力学时（TT）的儒略日
    start_jd_tt = start_time_utc.tt.jd
    end_jd_tt = end_time_utc.tt.jd

    print(f"力学时儒略日范围: {start_jd_tt} 到 {end_jd_tt}")

    # 使用numpy进行均匀抽样
    jd_times_tt = np.linspace(start_jd_tt, end_jd_tt, sample_count)

    # 一次性将所有力学时儒略日转换回钟表时（UTC）的年月日
    times_tt = Time(jd_times_tt, format="jd", scale="tt")
    times_utc = times_tt.utc  # 转换为UTC

    date_list = []
    for t in times_utc:
        iso_str = t.iso
        year, month, day, hour, minute = iso_to_ymdhm(iso_str)
        date_list.append((year, month, day, hour, minute))

    print(f"准备处理 {len(date_list)} 个样本...")

    all_differences = {}

    if parallel and len(date_list) > 1:
        # 确定进程数
        if max_workers is None:
            num_processes = os.cpu_count()
        else:
            num_processes = min(max_workers, len(date_list), os.cpu_count())

        print(f"使用并行处理，进程数: {num_processes}")
        with Pool(processes=num_processes) as pool:
            results = pool.map(process_single_date, date_list)

        # 合并结果
        for diffs in results:
            for key, values in diffs.items():
                if key not in all_differences:
                    all_differences[key] = []
                all_differences[key].extend(values)
    else:
        # 顺序处理
        for i, (year, month, day, hour, minute) in enumerate(date_list):
            print(f"正在处理样本 {i + 1}/{sample_count}: {year}-{month:02d}-{day:02d}")
            diffs = run_comparison(year, month, day, hour, minute)

            # 合并结果
            for key, values in diffs.items():
                if key not in all_differences:
                    all_differences[key] = []
                all_differences[key].extend(values)

    return all_differences


def calculate_statistics(all_differences):
    """
    计算统计信息
    """
    stats = {}

    for key, values in all_differences.items():
        # 过滤掉 NaN 值
        import math

        filtered_values = [v for v in values if not math.isnan(v)]
        if filtered_values:
            max_diff = max(abs(v) for v in filtered_values)
            avg_diff = (
                abs(sum(filtered_values) / len(filtered_values))
                if filtered_values
                else 0
            )
            stats[key] = {
                "max": max_diff,
                "avg": avg_diff,
                "count": len(filtered_values),
                "all_values": filtered_values,
            }

    return stats


def print_statistics(stats):
    """
    打印统计结果 - 分开视黄经和视黄纬
    """
    # 分离视黄经和视黄纬
    ecliptic_longitudes = {}  # 视黄经
    ecliptic_latitudes = {}  # 视黄纬
    julian_days = {}  # 儒略日

    for key, stat in stats.items():
        star_name, item_name = key
        if item_name == "视黄经":
            ecliptic_longitudes[key] = stat
        elif item_name == "视黄纬":
            ecliptic_latitudes[key] = stat
        elif item_name == "儒略":
            julian_days[key] = stat

    # 打印视黄经统计
    print("\n" + "=" * 120)
    print("视黄经差异统计")
    print("=" * 120)
    print(
        f"{'星体':<8} {'样本数':<6} {'最大误差(弧秒)':<15} {'平均误差(弧秒)':<15} {'误差范围(弧秒)':<25} {'标准差(弧秒)':<15} {'误差分布'}"
    )
    print("-" * 120)

    for key, stat in ecliptic_longitudes.items():
        star_name, item_name = key
        values = stat["all_values"]
        if values and len(values) > 0:
            min_val = min(values)
            max_val = max(values)
            std_dev = statistics.stdev(values) if len(values) > 1 else 0
            range_str = f"{min_val:.3f} ~ {max_val:.3f}"
            print(
                f"{star_name:<8} {stat['count']:<6} {stat['max']:<15.3f} {stat['avg']:<15.3f} {range_str:<25} {std_dev:<15.3f} "
            )

    # 打印视黄纬统计
    print("\n" + "=" * 120)
    print("视黄纬差异统计")
    print("=" * 120)
    print(
        f"{'星体':<8} {'样本数':<6} {'最大误差(弧秒)':<15} {'平均误差(弧秒)':<15} {'误差范围(弧秒)':<25} {'标准差(弧秒)':<15} {'误差分布'}"
    )
    print("-" * 120)

    for key, stat in ecliptic_latitudes.items():
        star_name, item_name = key
        values = stat["all_values"]
        if values and len(values) > 0:
            min_val = min(values)
            max_val = max(values)
            std_dev = statistics.stdev(values) if len(values) > 1 else 0
            range_str = f"{min_val:.3f} ~ {max_val:.3f}"
            print(
                f"{star_name:<8} {stat['count']:<6} {stat['max']:<15.3f} {stat['avg']:<15.3f} {range_str:<25} {std_dev:<15.3f} "
            )

    # 打印儒略日统计
    if julian_days:
        print("\n" + "=" * 120)
        print("儒略日差异统计")
        print("=" * 120)
        print(
            f"{'星体':<8} {'样本数':<6} {'最大误差(天)':<15} {'平均误差(天)':<15} {'误差范围(天)':<25} {'标准差(天)':<15} {'误差分布'}"
        )
        print("-" * 120)

        for key, stat in julian_days.items():
            star_name, item_name = key
            values = stat["all_values"]
            if values and len(values) > 0:
                min_val = min(values)
                max_val = max(values)
                std_dev = statistics.stdev(values) if len(values) > 1 else 0
                range_str = f"{min_val:.8f} ~ {max_val:.8f}"
                print(
                    f"{star_name:<8} {stat['count']:<6} {stat['max']:<15.8f} {stat['avg']:<15.8f} {range_str:<25} {std_dev:<15.8f} "
                )


def save_results_to_tsv(stats, output_file, start_date, end_date, sample_count):
    """
    将比较结果保存为TSV文件
    """
    print(f"正在将结果保存到TSV文件: {output_file}")

    # 准备数据
    rows = []

    for (celestial_body, coordinate_type), stat in stats.items():
        values = stat['all_values']
        if values:
            min_val = min(values)
            max_val = max(values)
            error_range = f"{min_val:.6f} ~ {max_val:.6f}"
        else:
            error_range = "N/A"

        row = {
            '天体': celestial_body,
            '坐标类型': coordinate_type,
            '样本数': stat['count'],
            '最大误差': stat['max'],
            '平均误差': stat['avg'],
            '误差范围': error_range,
            '标准差': statistics.stdev(values) if len(values) > 1 else 0
        }
        rows.append(row)

    # 创建DataFrame
    df = pd.DataFrame(rows)

    # 保存为TSV文件
    df.to_csv(output_file, sep='\t', index=False, encoding='utf-8')

    print(f"已保存 {len(df)} 行数据到 {output_file}")


def main():
    """
    主函数
    """
    # 创建解析器
    parser = argparse.ArgumentParser(description="比较寿星天文历和瑞士星历表的精度差异")
    parser.add_argument(
        "-s", "--start", required=False, help="开始日期 (格式: year-month-day)"
    )
    parser.add_argument(
        "-e", "--end", required=False, help="结束日期 (格式: year-month-day)"
    )
    parser.add_argument("--samples", type=int, required=False, help="样本数量")
    parser.add_argument("--parallel", action="store_true", help="启用并行处理")
    parser.add_argument(
        "--no-parallel", action="store_false", dest="parallel", help="禁用并行处理"
    )
    parser.add_argument("--max-workers", type=int, default=None, help="最大并行进程数")
    parser.add_argument("--output", type=str, required=False, help="输出TSV文件路径")
    parser.set_defaults(parallel=True)  # 默认启用并行处理

    args = parser.parse_args()

    # 检查命令行参数
    if args.start and args.end and args.samples:
        sample_count = args.samples

        # 现在可以处理公元前年份了
        start_date = args.start
        end_date = args.end
    else:
        # 默认参数：2023年1月1日到2023年12月31日，抽样10次
        start_date = "2023-1-1"
        end_date = "2023-12-31"
        sample_count = 10
        print("使用默认参数：2023年1月1日到2023年12月31日，抽样10次")

    print(f"时间范围: {start_date} 到 {end_date}")
    print(f"抽样数量: {sample_count}")
    print(f"并行处理: {'启用' if args.parallel else '禁用'}")
    if args.parallel:
        print(
            f"最大并行进程数: {args.max_workers if args.max_workers else os.cpu_count()}"
        )

    # 运行抽样比较
    all_differences = sample_and_compare(
        start_date,
        end_date,
        sample_count,
        parallel=args.parallel,
        max_workers=args.max_workers,
    )

    if not all_differences:
        print("没有获取到任何数据")
        return

    # 计算统计信息
    stats = calculate_statistics(all_differences)

    # 打印统计结果
    print_statistics(stats)

    # 如果指定了输出文件，则保存为TSV
    if args.output:
        save_results_to_tsv(stats, args.output, start_date, end_date, sample_count)
        print(f"\n结果已保存到: {args.output}")


if __name__ == "__main__":
    main()
