"""Build interactive WGS-84 Folium site selection map for Nanshan District."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import folium
import pandas as pd
from branca.element import Element

from viz_common import (
    BRAND_COLORS,
    GRADE_EDGE_COLORS,
    GRADE_FILL_COLORS,
    NAVY_PRIMARY,
)

FOLIUM_GRADE_FILL = {
    "S": "#1D4ED8",
    "A": "#60A5FA",
    "B": "#CBD5E1",
    "C": "#F1F5F9",
}


def _fmt_grid_geojson(grids_wgs, top5_rank_map: Dict[str, int]) -> Dict[str, Any]:
    """Attach clean formatted display fields to a copy of the 240 grids GeoDataFrame."""
    gdf = grids_wgs.copy()
    gdf["est_pop_fmt"] = gdf["est_population"].apply(lambda v: f"{v:,.0f} 人")
    gdf["score_fmt"] = gdf["total_score"].apply(lambda v: f"{v:.4f}")
    gdf["metro_dist_fmt"] = gdf["nearest_metro_m"].apply(lambda v: f"{v:.0f} m")
    gdf["gap_label"] = gdf.apply(
        lambda r: (
            f"Top {top5_rank_map[r['grid_id']]} 推荐蓝海"
            if r["grid_id"] in top5_rank_map
            else ("A级蓝海空白" if int(r["luckin_gap_flag"]) == 1 else "非蓝海/已覆盖")
        ),
        axis=1,
    )
    return json.loads(gdf.to_json())


def build_interactive_map(data: Dict[str, Any], out_html: Path) -> Path:
    """Create and save the WGS-84 interactive Folium HTML map with LayerControl."""
    m = folium.Map(
        location=[22.542, 113.938],
        zoom_start=12,
        tiles=None,
        control_scale=True,
        prefer_canvas=True,
    )
    folium.TileLayer(
        tiles="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
        attr="&copy; OpenStreetMap contributors &copy; CARTO",
        name="CartoDB 浅色底图 (推荐)",
        overlay=False,
        control=True,
    ).add_to(m)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap 标准底图", overlay=False, control=True).add_to(m)

    boundary_wgs = data["boundary_wgs"]
    subdistricts_wgs = data["subdistricts_wgs"]
    grids_wgs = data["grids_wgs"]
    stores_wgs = data["stores_wgs"]
    bo_df = data["blue_ocean_df"]
    top5_df = bo_df.head(5).copy()
    top5_rank_map = {r["grid_id"]: int(r["rank"]) for _, r in top5_df.iterrows()}

    # 1. Nanshan District Outer Boundary
    fg_boundary = folium.FeatureGroup(name="南山区行政边界 & 8街道边界", show=True)
    folium.GeoJson(
        json.loads(boundary_wgs.to_json()),
        style_function=lambda _: {
            "fillColor": "none",
            "color": NAVY_PRIMARY,
            "weight": 2.4,
            "fillOpacity": 0.0,
        },
        interactive=False,
    ).add_to(fg_boundary)
    folium.GeoJson(
        json.loads(subdistricts_wgs.to_json()),
        style_function=lambda _: {
            "fillColor": "none",
            "color": "#334155",
            "weight": 1.3,
            "dashArray": "5, 5",
            "fillOpacity": 0.0,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["subdistrict_cn", "population"],
            aliases=["街道名称:", "七普常住人口:"],
            localize=True,
        ),
    ).add_to(fg_boundary)
    fg_boundary.add_to(m)

    # 2. 240 x 1km Grids Choropleth Layer (S/A/B/C + Hover & Popup)
    fg_grids = folium.FeatureGroup(name="1km 综合分级网格 (S/A/B/C · 240格)", show=True)
    grids_json = _fmt_grid_geojson(grids_wgs, top5_rank_map)
    folium.GeoJson(
        grids_json,
        style_function=lambda feat: {
            "fillColor": FOLIUM_GRADE_FILL.get(feat["properties"]["grade"], "#F8FAFC"),
            "color": GRADE_EDGE_COLORS.get(feat["properties"]["grade"], "#94A3B8"),
            "weight": 0.8 if feat["properties"]["grade"] in ("S", "A") else 0.5,
            "fillOpacity": 0.42 if feat["properties"]["grade"] == "S" else (0.35 if feat["properties"]["grade"] == "A" else 0.22),
        },
        highlight_function=lambda _: {"weight": 2.2, "color": NAVY_PRIMARY, "fillOpacity": 0.60},
        tooltip=folium.GeoJsonTooltip(
            fields=["grid_id", "subdistrict_cn", "grade", "score_fmt", "est_pop_fmt", "office_poi_count", "competitor_count", "luckin_count", "gap_label"],
            aliases=["网格ID:", "所属街道:", "综合分级:", "综合得分:", "推算人口:", "写字楼POI:", "竞品门店:", "瑞幸门店:", "蓝海状态:"],
            sticky=True,
        ),
        popup=folium.GeoJsonPopup(
            fields=["grid_id", "subdistrict_cn", "grade", "score_fmt", "est_pop_fmt", "office_poi_count", "residential_poi_count", "metro_count", "metro_dist_fmt", "competitor_count", "luckin_count", "gap_label"],
            aliases=["网格ID", "所属街道", "综合分级", "综合得分", "推算人口", "写字楼POI", "住宅POI", "地铁站数", "最近地铁距", "竞品门店", "瑞幸门店", "蓝海状态"],
            localize=True,
        ),
    ).add_to(fg_grids)
    fg_grids.add_to(m)

    # 3. Top 5 Recommended Blue Ocean Grids Highlight Layer
    fg_top5 = folium.FeatureGroup(name="Top 5 推荐蓝海网格高亮 (NS_G149等)", show=True)
    top5_gdf = grids_wgs[grids_wgs["grid_id"].isin(top5_rank_map.keys())].copy()
    top5_json = _fmt_grid_geojson(top5_gdf, top5_rank_map)
    folium.GeoJson(
        top5_json,
        style_function=lambda _: {
            "fillColor": "#F59E0B",
            "color": NAVY_PRIMARY,
            "weight": 3.0,
            "fillOpacity": 0.55,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["gap_label", "grid_id", "subdistrict_cn", "score_fmt", "est_pop_fmt", "office_poi_count", "metro_dist_fmt", "competitor_count"],
            aliases=["推荐排名:", "网格ID:", "街道:", "综合得分:", "推算人口:", "写字楼POI:", "最近地铁:", "现有竞品:"],
        ),
    ).add_to(fg_top5)

    for _, r in top5_df.iterrows():
        rank = int(r["rank"])
        gid = r["grid_id"]
        popup_html = (
            f"<div style='font-family:sans-serif;min-width:210px;line-height:1.5'>"
            f"<div style='background:{NAVY_PRIMARY};color:#fff;padding:5px 8px;font-weight:bold;border-radius:4px 4px 0 0'>"
            f"Top {rank} 推荐蓝海 · {gid} ({r['subdistrict_cn']})</div>"
            f"<div style='padding:6px 8px;font-size:12px'>"
            f"<b>综合分级 / 得分：</b>A 级 · {r['total_score']:.4f}<br>"
            f"<b>推算常住人口：</b>{r['est_population']:,.0f} 人<br>"
            f"<b>写字楼 / 住宅 POI：</b>{int(r['office_poi_count'])} / {int(r['residential_poi_count'])}<br>"
            f"<b>地铁口 / 最近距离：</b>{int(r['metro_count'])} 个 / {r['nearest_metro_m']:.0f} m<br>"
            f"<b>现有瑞幸 / 竞品：</b>0 家 / {int(r['competitor_count'])} 家<br>"
            f"<b>中心坐标 (WGS-84)：</b>{r['center_lng']:.5f}, {r['center_lat']:.5f}"
            f"</div></div>"
        )
        folium.Marker(
            location=[float(r["center_lat"]), float(r["center_lng"])],
            popup=folium.Popup(popup_html, max_width=280),
            tooltip=f"Top {rank}: {gid} ({r['subdistrict_cn']}, 得分 {r['total_score']:.3f})",
            icon=folium.DivIcon(
                html=(
                    f"<div style='background:{NAVY_PRIMARY};color:#fff;border:2px solid #F59E0B;"
                    f"border-radius:50%;width:24px;height:24px;line-height:20px;text-align:center;"
                    f"font-weight:bold;font-size:12px;box-shadow:0 1px 4px rgba(0,0,0,0.4)'>{rank}</div>"
                ),
                icon_size=(24, 24),
                icon_anchor=(12, 12),
            ),
        ).add_to(fg_top5)
    fg_top5.add_to(m)

    # 4. Remaining 12 A-grade Blue Ocean Grids (optional toggle)
    other_bo_ids = set(bo_df["grid_id"].tolist()) - set(top5_rank_map.keys())
    fg_other_bo = folium.FeatureGroup(name="其余 12 个 A 级蓝海网格", show=False)
    other_bo_gdf = grids_wgs[grids_wgs["grid_id"].isin(other_bo_ids)].copy()
    folium.GeoJson(
        _fmt_grid_geojson(other_bo_gdf, top5_rank_map),
        style_function=lambda _: {
            "fillColor": "#FDE68A",
            "color": "#D97706",
            "weight": 1.8,
            "dashArray": "4, 3",
            "fillOpacity": 0.48,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["grid_id", "subdistrict_cn", "score_fmt", "est_pop_fmt", "office_poi_count", "competitor_count"],
            aliases=["网格ID:", "街道:", "综合得分:", "推算人口:", "写字楼POI:", "现有竞品:"],
        ),
    ).add_to(fg_other_bo)
    fg_other_bo.add_to(m)

    # 5. Coffee Store Layers (Luckin 193 with 30 sampled annotations + Starbucks 111 + Manner 64 + Cotti 45)
    fg_luckin = folium.FeatureGroup(name="瑞幸咖啡 (193家 · 含30家点评样本)", show=True)
    lk_df = stores_wgs[stores_wgs["brand"] == "Luckin"]
    for _, s in lk_df.iterrows():
        is_sampled = pd.notna(s["dianping_review_count"])
        if is_sampled:
            src_cn = "大众点评" if s["data_source"] == "dianping" else "高德回退"
            popup_html = (
                f"<div style='font-family:sans-serif;min-width:215px;font-size:12px;line-height:1.5'>"
                f"<div style='background:{NAVY_PRIMARY};color:#fff;padding:4px 8px;font-weight:bold'>★ 抽样瑞幸门店</div>"
                f"<div style='padding:6px 8px'>"
                f"<b>{s['name']}</b><br>"
                f"街道/网格：{s['subdistrict_cn']} · {s['grid_id']}<br>"
                f"地址：{s['address']}<br>"
                f"<hr style='margin:4px 0'>"
                f"<b>实测评论数：</b>{int(s['dianping_review_count'])} 条（{src_cn}）<br>"
                f"<b>门店评分：</b>{s['dianping_rating']:.1f} | 场景：{s['store_scene_note']}<br>"
                f"<b>OLS 预测 / 残差：</b>{s['predicted_reviews']:.1f} / {s['residual_reviews']:+.1f}"
                f"</div></div>"
            )
            folium.CircleMarker(
                location=[float(s["lat"]), float(s["lng"])],
                radius=6.8,
                color="#F59E0B",
                weight=2.2,
                fill=True,
                fill_color=NAVY_PRIMARY,
                fill_opacity=0.95,
                tooltip=f"★ {s['name']} | 评论 {int(s['dianping_review_count'])}条 (残差 {s['residual_reviews']:+.0f})",
                popup=folium.Popup(popup_html, max_width=290),
            ).add_to(fg_luckin)
        else:
            popup_html = (
                f"<div style='font-family:sans-serif;font-size:12px;line-height:1.45'>"
                f"<b>{s['name']}</b><br>品牌：瑞幸咖啡<br>"
                f"街道/网格：{s['subdistrict_cn']} · {s['grid_id']}<br>"
                f"地址：{s['address']}</div>"
            )
            folium.CircleMarker(
                location=[float(s["lat"]), float(s["lng"])],
                radius=4.5,
                color="#FFFFFF",
                weight=1.0,
                fill=True,
                fill_color=BRAND_COLORS["Luckin"],
                fill_opacity=0.85,
                tooltip=f"{s['name']} ({s['grid_id']})",
                popup=folium.Popup(popup_html, max_width=250),
            ).add_to(fg_luckin)
    fg_luckin.add_to(m)

    comp_specs = [
        ("Starbucks", "星巴克 (111家)", True),
        ("Manner", "Manner (64家)", False),
        ("Cotti", "库迪咖啡 (45家)", False),
    ]
    for brand, layer_name, default_show in comp_specs:
        fg_c = folium.FeatureGroup(name=layer_name, show=default_show)
        sub_c = stores_wgs[stores_wgs["brand"] == brand]
        for _, s in sub_c.iterrows():
            popup_html = (
                f"<div style='font-family:sans-serif;font-size:12px;line-height:1.45'>"
                f"<b>{s['name']}</b><br>品牌：{brand}<br>"
                f"街道/网格：{s['subdistrict_cn']} · {s['grid_id']}<br>"
                f"地址：{s['address']}</div>"
            )
            folium.CircleMarker(
                location=[float(s["lat"]), float(s["lng"])],
                radius=4.3,
                color="#FFFFFF",
                weight=0.9,
                fill=True,
                fill_color=BRAND_COLORS[brand],
                fill_opacity=0.85,
                tooltip=f"{s['name']} ({brand})",
                popup=folium.Popup(popup_html, max_width=240),
            ).add_to(fg_c)
        fg_c.add_to(m)

    folium.LayerControl(collapsed=False, position="topright").add_to(m)

    # Custom Title & Legend Overlay
    overlay_html = f"""
    <div style="position:fixed; top:12px; left:54px; z-index:9999; background:rgba(0,34,171,0.94);
         color:#fff; padding:10px 15px; border-radius:8px; border-left:5px solid #C89B3C;
         box-shadow:0 2px 10px rgba(0,0,0,0.22); font-family:'PingFang SC','Microsoft YaHei',sans-serif;">
      <div style="font-size:15px; font-weight:bold;">瑞幸咖啡 · 深圳南山区选址空间决策交互地图</div>
      <div style="font-size:11.5px; color:#DCE6FF; margin-top:2px;">
        CRS: WGS-84 (EPSG:4326) | 240 个 1km 网格 · 413 家咖啡门店 · 17 个 A 级蓝海缺口（含 Top 5 推荐）
      </div>
    </div>
    <div style="position:fixed; bottom:24px; left:14px; z-index:9999; background:rgba(255,255,255,0.95);
         padding:10px 12px; border-radius:8px; border:1px solid #CBD5E1; font-size:11.5px;
         box-shadow:0 2px 8px rgba(0,0,0,0.16); font-family:'PingFang SC','Microsoft YaHei',sans-serif; line-height:1.6;">
      <div style="font-weight:bold; color:{NAVY_PRIMARY}; margin-bottom:4px;">图例说明</div>
      <div><span style="display:inline-block;width:12px;height:12px;background:#1D4ED8;opacity:0.5;border:1px solid #1D4ED8;vertical-align:middle;"></span> S 级网格 (25) &nbsp;
           <span style="display:inline-block;width:12px;height:12px;background:#60A5FA;opacity:0.5;border:1px solid #60A5FA;vertical-align:middle;"></span> A 级网格 (48)</div>
      <div><span style="display:inline-block;width:12px;height:12px;background:#CBD5E1;opacity:0.5;border:1px solid #94A3B8;vertical-align:middle;"></span> B 级网格 (84) &nbsp;
           <span style="display:inline-block;width:12px;height:12px;background:#F1F5F9;border:1px solid #CBD5E1;vertical-align:middle;"></span> C 级网格 (83)</div>
      <div><span style="display:inline-block;width:12px;height:12px;background:#F59E0B;border:2px solid {NAVY_PRIMARY};vertical-align:middle;"></span> Top 5 推荐蓝海网格</div>
      <hr style="margin:5px 0; border-color:#E2E8F0;">
      <div><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{NAVY_PRIMARY};border:2px solid #F59E0B;vertical-align:middle;"></span> 瑞幸抽样店 (30) &nbsp;
           <span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:{NAVY_PRIMARY};vertical-align:middle;"></span> 瑞幸常规店 (163)</div>
      <div><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:{BRAND_COLORS['Starbucks']};vertical-align:middle;"></span> 星巴克 (111) &nbsp;
           <span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:{BRAND_COLORS['Manner']};vertical-align:middle;"></span> Manner (64) &nbsp;
           <span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:{BRAND_COLORS['Cotti']};vertical-align:middle;"></span> 库迪 (45)</div>
    </div>
    """
    m.get_root().html.add_child(Element(overlay_html))

    out_html.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(out_html))
    return out_html
