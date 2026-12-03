<?php
$out=array();
function blocks($html){ $r=array(); preg_match_all('/<(h2|p|li)[^>]*>(.*?)<\/\1>/s',$html,$m,PREG_SET_ORDER); foreach($m as $x){ $t=trim(html_entity_decode(wp_strip_all_tags(preg_replace('/<br\s*\/?>/',' ',$x[2])),ENT_QUOTES,'UTF-8')); if($t!=='') $r[]=array($x[1],$t);} return $r; }
foreach(get_posts(array('post_type'=>array('yev_cours','post'),'numberposts'=>-1,'post_status'=>'publish','orderby'=>'ID','order'=>'ASC')) as $p){
  $meta=array(); foreach(get_post_meta($p->ID) as $k=>$v){ if(strpos($k,'yev_')===0) $meta[$k]=$v[0]; }
  $out[]=array('id'=>$p->ID,'type'=>$p->post_type,'slug'=>$p->post_name,'title'=>$p->post_title,'excerpt'=>$p->post_excerpt,'blocks'=>blocks($p->post_content),'meta'=>$meta,'cats'=>wp_get_post_categories($p->ID,array('fields'=>'names')));
}
file_put_contents(getenv('OUTF'), json_encode($out,JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT));
