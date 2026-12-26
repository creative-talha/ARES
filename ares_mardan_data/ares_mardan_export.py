"""Export a Mardan OSM road graph and emergency facilities to CSV.
Run: python ares_mardan_export.py
Internet required. Source: OpenStreetMap via Overpass API.
"""
import csv, json, math, urllib.parse, urllib.request
from pathlib import Path

OUT = Path('ares_mardan_data')
OUT.mkdir(exist_ok=True)
# Approximate Mardan city bounding box, not official district limits.
S,W,N,E = 34.16,72.00,34.25,72.12
roads = 'motorway|trunk|primary|secondary|tertiary|unclassified|residential|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link'
q = f'''[out:json][timeout:120];
(way["highway"~"^({roads})$"]({S},{W},{N},{E});)->.roads;
(.roads;>;)->.network;
(.network;nwr["amenity"~"^(hospital|police|fire_station)$"]({S},{W},{N},{E}););
out center;'''
url='https://overpass-api.de/api/interpreter'
req=urllib.request.Request(url, data=urllib.parse.urlencode({'data':q}).encode(), headers={'User-Agent':'ARES-DSA-Student-Project/1.0'})
with urllib.request.urlopen(req, timeout=150) as r: data=json.load(r)
if 'remark' in data: raise RuntimeError(data['remark'])
els=data['elements']; nodes={x['id']:x for x in els if x['type']=='node'}

def distance(a,b):
    p1,p2=map(math.radians,[a['lat'],b['lat']]); dp=p2-p1; dl=math.radians(b['lon']-a['lon'])
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 6371000*2*math.asin(min(1,math.sqrt(h)))
def write(name, fields, rows):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)
ways=[x for x in els if x['type']=='way' and x.get('tags',{}).get('highway') and 'nodes' in x]
used=set(); edges=[]
for way in ways:
    t=way['tags']; ids=way['nodes']; direction=t.get('oneway','no')
    for a,b in zip(ids,ids[1:]):
        if a not in nodes or b not in nodes: continue
        used.update((a,b)); d=round(distance(nodes[a],nodes[b]),2)
        base=[d,t.get('name',''),t['highway'],way['id']]
        if direction!='-1': edges.append([a,b,*base])
        if direction not in ('yes','1','true') and not (direction=='no' and t.get('junction')=='roundabout'): edges.append([b,a,*base])
write('road_nodes.csv',['node_id','latitude','longitude'],([i,nodes[i]['lat'],nodes[i]['lon']] for i in sorted(used)))
write('road_edges.csv',['from_node','to_node','distance_m','road_name','road_type','osm_way_id'],edges)
fac=[]
for x in els:
    t=x.get('tags',{}); typ=t.get('amenity')
    if typ not in ('hospital','police','fire_station'): continue
    p=x if x['type']=='node' else x.get('center')
    if not p: continue
    nearest=min(used,key=lambda i:distance(p,nodes[i])) if used else None
    fac.append([f"{x['type']}/{x['id']}",t.get('name',''),typ,p['lat'],p['lon'],nearest,round(distance(p,nodes[nearest]),2) if nearest else None])
write('locations.csv',['osm_id','name','facility_type','latitude','longitude','nearest_road_node','snap_distance_m'],fac)
print(f'Exported {len(used)} road nodes, {len(edges)} directed edges, {len(fac)} facilities to {OUT}')
