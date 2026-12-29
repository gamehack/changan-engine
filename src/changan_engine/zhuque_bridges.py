"""Independent Zhuque crossing study; observed qualitative organization only."""
import numpy as np
from .xingqing_study import WATER_PALETTE,WATER
PAL={n.split(':')[1]:i for i,n in enumerate(WATER_PALETTE)}
SOURCES={
 'field_report':'https://www.unesco-hist.org/index.php?id=2333&r=article/info',
 'archaeology_review':'https://m.thepaper.cn/newsDetail_forward_24096022',
 'award':'https://wwj.baoji.gov.cn/col1896/col9958/202303/t20230317_857140.html',
}
def plan():
    return dict(classification='PRIVATE_ZHUQUE_FIVE_BRIDGES_STUDY',historical_ready=False,accepted_origin=None,
       source_road_span_m=130,road_span_note='Approximate reported street width; alternative 127m and 129.32m estimates site-specific. Not whole-city uniform width.',
       road=[63,0,193,160],centers=[88,108,128,148,168],widths=[7,7,9,7,7],
       canal=[8,74,248,86],deck_y=68,water_top_y=67,canal_depth=2,
       support_count=[4,4,5,4,4],known=dict(bridges=5,orientation='north-south',arrangement='equally spaced, middle widest',
       main_axis='central bridge aligned with central Mingde gateway',watercourse='east-west, over 1000m traces reported, full extent unknown',
       foundation='brick banks, stone bases, timber deck inferred by excavators',chronology='possibly Sui/early Tang excavation; later repairs; exact 750 phase unresolved'),
       hypothesis='All exact bridge sizes, interval, canal depth and height, deck and guard dimensions are engineering choices. Canal truncated and capped for safe independent visualization.',
       city_candidate_difference_m=-19,city_candidate_note='Synthetic 7th row 4517 minus imperial south edge 3336 = 1181m; report says over 1200m. No automatic placement or road width replacement.',
       sources=SOURCES)

def study(m):
    if m!=plan():raise ValueError('Only explicit private design')
    a=np.zeros((384,160,256),np.uint8);a[0]=PAL['bedrock'];a[1:129]=PAL['stone'];a[129:132]=PAL['dirt'];a[132]=PAL['grass_block']
    a[132,:,63:193]=PAL['gravel'];a[132,57:70,:]=PAL['gravel']
    # Two-depth stepped channel; capped at both ends. Retaining wall outside water.
    a[131:133,74:86,8:248]=PAL['stone_bricks'];a[132,75:85,9:247]=0
    a[130:132,76:84,9:247]=WATER
    a[132,74:75,8:248]=PAL['stone_bricks'];a[132,85:86,8:248]=PAL['stone_bricks']
    # Drain channel visualization beyond bridge bounds kept distinct from the full real canal.
    for x,w,n in zip(m['centers'],m['widths'],m['support_count']):
        u,U=x-w//2,x+w//2+1
        # Stepped brick ends, stone bases and columns capped by timber deck.
        for z in (75,84):
            a[130:132,z:z+1,u:U]=PAL['stone_bricks']
        for xx in range(u,U,2):
            for z in (76,83):
                a[130,z,xx]=PAL['stone_bricks'];a[131,z,xx]=PAL['oak_log']
        a[132,73:87,u:U]=PAL['oak_log']
        a[133,74:86,u]=PAL['oak_log'];a[133,74:86,U-1]=PAL['oak_log']
    return a
