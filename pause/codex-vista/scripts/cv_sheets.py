"""Build small comparison and audit sheets from captured views, leaving all originals untouched."""
from pathlib import Path
import sys
from PIL import Image, ImageOps, ImageDraw, ImageFont
v=Path(__file__).parent
pictures=Path('shots/photo/fix-vista')
font=ImageFont.truetype('C:/Windows/Fonts/msjhbd.ttc',18)
def sheet(out,views,cols,w):
    h=int(w*9/16)
    pic=Image.new('RGB',(w*cols,((len(views)+cols-1)//cols)*(h+30)),(24,28,31))
    pen=ImageDraw.Draw(pic)
    for i,(path,caption) in enumerate(views):
        x,y=i%cols*w,i//cols*(h+30)
        if not path.exists():raise RuntimeError(path)
        with Image.open(path) as sample:
            small=ImageOps.contain(sample,(w-2,h),Image.Resampling.LANCZOS)
            pic.paste(small,(x+(w-small.width)//2,y+(h-small.height)//2))
        pen.text((x+9,y+h+1),caption,fill=(225,234,236),font=font)
    pic.save(out,quality=92)
if 'dorm' in sys.argv:
    entries=sorted((pictures/'dormcv').glob('*.jpg'))
    print(len(entries))
    views=[(j,j.stem.replace('hall','走廊')) for j in entries]
    for k in range(0,len(views),16):
        sheet(v/f'audit{k//16}.jpg',views[k:k+16],4,340)
if 'lib' in sys.argv:
    ref=v.parent.parent/'walls/ref_lib/h14.jpg'
    images=[(ref,'浩然圖書館　參考照片'),(pictures/'libcv3/entry2.jpg','遊戲試作　服務大廳'),(pictures/'libcv2/l_floor.jpg','修改前　地坪'),(pictures/'libcv3/l_floor.jpg','修改後　石材與鑲邊'),(pictures/'libcv3/l_desk.jpg','櫃臺內側'),(pictures/'libcv3/frontdesk.jpg','服務臺與雕塑')]
    sheet(pictures/'vista_haoran.jpg',images,2,785)
if 'ten' in sys.argv:
    names=['旺宏館','大禮堂','風雲樓','水木生活中心','體育館','人文社會學院','教育館','工程一館','台達館','資電館']
    views=[(p,names[int(p.stem[:2])]) for p in sorted((pictures/'halls_cv').glob('[0-9]*.jpg'))]
    for k in range(0,len(views),9):
        sheet(v/f'halls{k//9}.jpg',views[k:k+9],3,440)

if 'compare' in sys.argv:
    views=[]
    examples=[('文齋_1hall','文齋　走廊與電表'),('信齋A_3寢室','信齋　上舖與書桌'),('靜齋_1齋K','靜齋　齋Ｋ')]
    with Image.open(pictures/'rooms_8.jpg') as source:
        for n,(path,caption) in enumerate(examples):
            ref=v/f'compare{n}.jpg'
            source.crop((0,n*450,600,(n+1)*450)).save(ref,quality=96)
            views.extend([(ref,'參考照片　清大宿舍'),(pictures/'dormcv'/(path+'.jpg'),caption)])
    for path,caption in [('誠齋_1寢室','誠齋　寢室'),('善齋_2hall','善齋　走廊'),('雅齋_1公共廚房','雅齋　公共廚房'),('儒齋_1寢室','儒齋　窗邊座位')]:
        views.append((pictures/'dormcv'/(path+'.jpg'),caption))
    sheet(pictures/'vista_dorms.jpg',views,2,666)
if 'report' in sys.argv:
    hall=pictures/'halls_cv'
    final=pictures/'halls_final'
    latest=(final/'00_hall1.jpg').is_file()
    ref=v.parent.parent/'walls/ref_lib/h14.jpg'
    v1=pictures/'libcv3'
    images=[(ref,'浩然圖書館　參考照片'),(hall/'entry2.jpg','二樓試作　服務大廳'),(pictures/'libcv2/l_floor.jpg','修改前　地坪'),(hall/'granite.jpg','修改後　石材與鑲邊'),(v1/'l_desk.jpg','櫃臺內側'),(hall/'frontdesk.jpg','服務臺與雕塑')]
    sheet(pictures/'vista_haoran.jpg',images,2,765)
    images=[(v/'ref/lib/National_Tsing_Hua_University_Library_2022_03_jpg.jpg','旺宏館　參考照片'),((final if latest else hall)/'00_hall1.jpg','旺宏館　中庭'),(hall/'01_sign.jpg','大禮堂'),(hall/'02_sign.jpg','風雲樓'),((final/'01_sign.jpg' if (final/'01_sign.jpg').exists() else hall/'03_gate.jpg'),'水木生活中心'),(hall/'04_sign.jpg','體育館'),(hall/'05_gate.jpg','人文社會學院'),(hall/'06_sign.jpg','教育館'),(hall/'07_gate.jpg','工程一館'),(hall/'08_sign.jpg','台達館'),(hall/'09_gate.jpg','資電館'),((final if latest else hall)/'00_sign.jpg','旺宏館　樓層索引')]
    sheet(pictures/'vista_halls.jpg',images,3,644)
