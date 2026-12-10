import os
import re
import json
import base64
import struct
import sqlite3
import time

try:
    from PIL import Image
except Exception:  # Pillow 가 없어도 사진 등록은 되게
    Image = None

try:
    import requests
except Exception:  # 알라딘 검색만 '직접 입력'으로 안내하고 나머지는 그대로 동작
    requests = None

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

SEED_JSON = r"""[{"id":1,"notion_id":"3b4b55c8-04e2-80f5-b0e8-f9e05e4989b4","title":"초역 니체의 말","author":"프리드리히 니체","genre":"인문","status":"sel","kind":"book","date":"2026-11-06","place":"정자역","picker":"포","nth":35,"tries":5,"note":"","pages":276,"height_mm":188,"spine":"assets/spines/299821712.webp","sw":0.1333,"color":"#767675","ink":"#fff","cover":"assets/covers/299821712.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280f5b0e8f9e05e4989b4"},{"id":2,"notion_id":"3f4b55c8-04e2-80c5-9f9c-e617f10cd81f","title":"폭풍의 언덕","author":"에밀리 브론테","genre":"장편 소설","status":"sel","kind":"book","date":"2026-10-19","place":"정자역","picker":"봉","nth":34,"tries":1,"note":"","pages":572,"height_mm":225,"spine":"assets/spines/549352.webp","sw":0.1021,"color":"#90ac91","ink":"#221d17","cover":"assets/covers/549352.webp","notion_url":"https://app.notion.com/p/3f4b55c804e280c59f9ce617f10cd81f"},{"id":3,"notion_id":"3f4b55c8-04e2-8064-ac8c-d6f559f00c35","title":"트렌드 코리아 2027","author":"김난도","genre":"인문","status":"sel","kind":"book","date":"2026-10-09","place":"인계동 카페오티티","picker":"","nth":33,"tries":0,"note":"그냥 때 되어서 선정","pages":452,"height_mm":225,"spine":"assets/spines/401344136.webp","sw":0.0917,"color":"#e8cfc3","ink":"#221d17","cover":"assets/covers/401344136.webp","notion_url":"https://app.notion.com/p/3f4b55c804e28064ac8cd6f559f00c35"},{"id":4,"notion_id":"3b4b55c8-04e2-809a-889f-cb0a8c1f24ab","title":"낭만적 연애와 그 후의 일상","author":"알랭 드 보통","genre":"장편 소설","status":"sel","kind":"book","date":"2026-09-30","place":"강남역 11번출구 할리스","picker":"봉","nth":32,"tries":3,"note":"","pages":300,"height_mm":210,"spine":"assets/spines/97898944.webp","sw":0.1062,"color":"#e1e4e8","ink":"#221d17","cover":"assets/covers/97898944.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2809a889fcb0a8c1f24ab"},{"id":5,"notion_id":"3a7b55c8-04e2-8007-8896-f3a242f5d034","title":"어른의 어휘력","author":"유선경","genre":"인문","status":"sel","kind":"book","date":"2026-09-10","place":"반포 한강공원","picker":"빈","nth":31,"tries":1,"note":"","pages":308,"height_mm":204,"spine":"assets/spines/315186750.webp","sw":0.1062,"color":"#64ad99","ink":"#221d17","cover":"assets/covers/315186750.webp","notion_url":"https://app.notion.com/p/3a7b55c804e280078896f3a242f5d034"},{"id":6,"notion_id":"3a6b55c8-04e2-80ec-8b24-d8e60b811445","title":"북숭이 2주년 기념행사","author":"","genre":"","status":"sel","kind":"event","date":"2026-08-25","place":"빅쮸 하우스","picker":"","nth":null,"tries":0,"note":"gpt 추천 책 읽고 소감문 낭독 및 중고 서적 선물","pages":null,"height_mm":null,"sw":0.08,"color":"#786e5f","ink":"#fff","notion_url":"https://app.notion.com/p/3a6b55c804e280ec8b24d8e60b811445"},{"id":7,"notion_id":"380b55c8-04e2-8050-8b18-cd44b281d6b3","title":"최소한의 세계사","author":"이다지","genre":"인문","status":"sel","kind":"book","date":"2026-08-05","place":"강남 나폴리회관","picker":"림","nth":30,"tries":1,"note":"","pages":472,"height_mm":210,"spine":"assets/spines/392647802.webp","sw":0.1271,"color":"#afd1d5","ink":"#221d17","cover":"assets/covers/392647802.webp","notion_url":"https://app.notion.com/p/380b55c804e280508b18cd44b281d6b3"},{"id":8,"notion_id":"380b55c8-04e2-8025-aeed-de6c7ed12aef","title":"FBI 행동의 심리학","author":"조 내버로","genre":"자기계발","status":"sel","kind":"book","date":"2026-07-23","place":"강남 파이브가이즈","picker":"빈","nth":29,"tries":1,"note":"","pages":316,"height_mm":225,"spine":"assets/spines/305371780.webp","sw":0.0813,"color":"#262119","ink":"#fff","cover":"assets/covers/305371780.webp","notion_url":"https://app.notion.com/p/380b55c804e28025aeedde6c7ed12aef"},{"id":9,"notion_id":"2d2b55c8-04e2-8054-bc59-ccae160da7e7","title":"지구 끝의 온실","author":"김초엽","genre":"장편 소설","status":"sel","kind":"book","date":"2026-07-10","place":"강남 ab카페","picker":"빅","nth":28,"tries":2,"note":"어쩌다 읽게 됐더라..아마 12월 16일에 정한 것 같음","pages":392,"height_mm":188,"spine":"assets/spines/276926308.webp","sw":0.0979,"color":"#757c9d","ink":"#fff","cover":"assets/covers/276926308.webp","notion_url":"https://app.notion.com/p/2d2b55c804e28054bc59ccae160da7e7"},{"id":10,"notion_id":"36bb55c8-04e2-80fc-8ce7-eb73e31c07f4","title":"얼굴들","author":"이동원","genre":"장편 소설","status":"sel","kind":"book","date":"2026-06-15","place":"강남 더달달","picker":"","nth":27,"tries":0,"note":"← 이때부터 수빈 계속 참석","pages":372,"height_mm":210,"spine":"assets/spines/378952916.webp","sw":0.1,"color":"#b1b6bf","ink":"#221d17","cover":"assets/covers/378952916.webp","notion_url":"https://app.notion.com/p/36bb55c804e280fc8ce7eb73e31c07f4"},{"id":11,"notion_id":"342b55c8-04e2-8070-9bb6-d30a08ec5868","title":"최소한의 삼국지","author":"최태성","genre":"인문","status":"sel","kind":"book","date":"2026-05-20","place":"강남 파리크라상","picker":"","nth":26,"tries":2,"note":"그냥 림쮸가 삼국지 책을 사서 읽게 됨","pages":352,"height_mm":210,"spine":"assets/spines/377732124.webp","sw":0.1,"color":"#e2dfdb","ink":"#221d17","cover":"assets/covers/377732124.webp","notion_url":"https://app.notion.com/p/342b55c804e280709bb6d30a08ec5868"},{"id":12,"notion_id":"29ab55c8-04e2-80d5-8c82-fe73bd004278","title":"긴키 지방의 어느 장소에 대하여","author":"세스지","genre":"장편 소설","status":"sel","kind":"book","date":"2025-12-16","place":"빅쮸 하우스","picker":"림","nth":25,"tries":1,"note":"","pages":312,"height_mm":188,"spine":"assets/spines/361603044.webp","sw":0.0958,"color":"#c2697a","ink":"#fff","cover":"assets/covers/361603044.webp","notion_url":"https://app.notion.com/p/29ab55c804e280d58c82fe73bd004278"},{"id":13,"notion_id":"293b55c8-04e2-80d4-a4eb-fdc754077cd6","title":"지리의 힘","author":"팀 마샬","genre":"정치/사회","status":"sel","kind":"book","date":"2025-12-01","place":"사당역","picker":"","nth":24,"tries":1,"note":"모두가 완독하지 못하고 모임","pages":592,"height_mm":225,"spine":"assets/spines/408966308.webp","sw":0.1229,"color":"#f9f5f5","ink":"#221d17","cover":"assets/covers/408966308.webp","notion_url":"https://app.notion.com/p/293b55c804e280d4a4ebfdc754077cd6"},{"id":14,"notion_id":"29ab55c8-04e2-800d-b989-fbc7ecf148a4","title":"트렌드 코리아 2026","author":"김난도 외 11인","genre":"경제/경영","status":"sel","kind":"book","date":"2025-10-27","place":"빅쮸 하우스","picker":"봉","nth":23,"tries":1,"note":"← 사실 봉돌림","pages":424,"height_mm":225,"spine":"assets/spines/371447935.webp","sw":0.0875,"color":"#cdbab5","ink":"#221d17","cover":"assets/covers/371447935.webp","notion_url":"https://app.notion.com/p/29ab55c804e2800db989fbc7ecf148a4"},{"id":15,"notion_id":"269b55c8-04e2-8007-b223-f6cac9bb10f6","title":"사랑의 기술","author":"에리히 프롬","genre":"인문","status":"sel","kind":"book","date":"2025-09-25","place":"강남 커피빈","picker":"","nth":22,"tries":4,"note":"","pages":240,"height_mm":198,"spine":"assets/spines/396664519.webp","sw":0.075,"color":"#d5cdc2","ink":"#221d17","cover":"assets/covers/396664519.webp","notion_url":"https://app.notion.com/p/269b55c804e28007b223f6cac9bb10f6"},{"id":16,"notion_id":"22cb55c8-04e2-8027-92bb-df7bb4bb143d","title":"피프티 피플","author":"정세랑","genre":"장편 소설","status":"sel","kind":"book","date":"2025-09-09","place":"강남 더달달","picker":"림","nth":21,"tries":1,"note":"","pages":488,"height_mm":188,"spine":"assets/spines/277214767.webp","sw":0.0979,"color":"#c2b5e7","ink":"#221d17","cover":"assets/covers/277214767.webp","notion_url":"https://app.notion.com/p/22cb55c804e2802792bbdf7bb4bb143d"},{"id":17,"notion_id":"269b55c8-04e2-8063-96b8-e3e3798275f2","title":"북숭이 1주년 기념행사","author":"","genre":"","status":"sel","kind":"event","date":"2025-08-22","place":"빅쮸 하우스","picker":"","nth":null,"tries":0,"note":"이때부터 돌땡 계속 참석","pages":null,"height_mm":null,"sw":0.08,"color":"#786e5f","ink":"#fff","notion_url":"https://app.notion.com/p/269b55c804e2806396b8e3e3798275f2"},{"id":18,"notion_id":"21bb55c8-04e2-80f6-a979-de91ca7c3201","title":"혼모노","author":"성해나","genre":"단편 소설","status":"sel","kind":"book","date":"2025-07-23","place":"판교역","picker":"포","nth":20,"tries":2,"note":"","pages":368,"height_mm":188,"spine":"assets/spines/361016676.webp","sw":0.1125,"color":"#aa7658","ink":"#fff","cover":"assets/covers/361016676.webp","notion_url":"https://app.notion.com/p/21bb55c804e280f6a979de91ca7c3201"},{"id":19,"notion_id":"218b55c8-04e2-8014-b6d8-fca0686c9bad","title":"EBS 다큐프라임 자본주의","author":"EBS 자본주의 제작팀","genre":"경제/경영","status":"sel","kind":"book","date":"2025-07-09","place":"서현역 삼겹살","picker":"빅","nth":19,"tries":1,"note":"","pages":388,"height_mm":223,"spine":"assets/spines/31642609.webp","sw":0.1,"color":"#e3cd62","ink":"#221d17","cover":"assets/covers/31642609.webp","notion_url":"https://app.notion.com/p/218b55c804e28014b6d8fca0686c9bad"},{"id":20,"notion_id":"213b55c8-04e2-8089-95b1-d9587da62a40","title":"어른의 행복은 조용하다","author":"태수","genre":"시/에세이","status":"sel","kind":"book","date":"2025-06-23","place":"정자역 햄버거","picker":"빅","nth":18,"tries":1,"note":"","pages":288,"height_mm":188,"spine":"assets/spines/393597412.webp","sw":0.0792,"color":"#d3e3e5","ink":"#221d17","cover":"assets/covers/393597412.webp","notion_url":"https://app.notion.com/p/213b55c804e2808995b1d9587da62a40"},{"id":21,"notion_id":"1fcb55c8-04e2-807f-a8b8-e64d27f998b3","title":"희망","author":"양귀자","genre":"장편 소설","status":"sel","kind":"book","date":"2025-06-12","place":"정자역 타코","picker":"롱","nth":17,"tries":1,"note":"","pages":600,"height_mm":210,"spine":"assets/spines/244151572.webp","sw":0.1604,"color":"#875776","ink":"#fff","cover":"assets/covers/244151572.webp","notion_url":"https://app.notion.com/p/1fcb55c804e2807fa8b8e64d27f998b3"},{"id":22,"notion_id":"1deb55c8-04e2-80c0-8744-eb2ad8f52edd","title":"트럼프 2.0 시대","author":"박종훈","genre":"경제/경영","status":"sel","kind":"book","date":"2025-05-22","place":"빅쮸 하우스","picker":"","nth":16,"tries":2,"note":"여태 나온 후보 도서 중 하나를 추가로 읽음","pages":268,"height_mm":210,"spine":"assets/spines/351631229.webp","sw":0.1,"color":"#e8e8e4","ink":"#221d17","cover":"assets/covers/351631229.webp","notion_url":"https://app.notion.com/p/1deb55c804e280c08744eb2ad8f52edd"},{"id":23,"notion_id":"1c8b55c8-04e2-80db-8e34-e81d253a25ca","title":"악마와 함께 춤을","author":"크리스타 K. 토마슨","genre":"인문","status":"sel","kind":"book","date":"2025-05-22","place":"빅쮸 하우스","picker":"림","nth":15,"tries":1,"note":"","pages":300,"height_mm":210,"spine":"assets/spines/354087370.webp","sw":0.0813,"color":"#0f0a0a","ink":"#fff","cover":"assets/covers/354087370.webp","notion_url":"https://app.notion.com/p/1c8b55c804e280db8e34e81d253a25ca"},{"id":24,"notion_id":"1b8b55c8-04e2-8041-89f9-e5a84b21f6e7","title":"지적 대화를 위한 넓고 얕은 지식 1","author":"채사장","genre":"인문","status":"sel","kind":"book","date":"2025-04-01","place":"광교 41F 스타벅스","picker":"림","nth":14,"tries":1,"note":"","pages":388,"height_mm":210,"spine":"assets/spines/228727924.webp","sw":0.1083,"color":"#a8a4a3","ink":"#221d17","cover":"assets/covers/228727924.webp","notion_url":"https://app.notion.com/p/1b8b55c804e2804189f9e5a84b21f6e7"},{"id":25,"notion_id":"1a5b55c8-04e2-8058-9416-dde018d1dce9","title":"사서함 110호의 우편물","author":"이도우","genre":"장편 소설","status":"sel","kind":"book","date":"2025-03-16","place":"행궁동 시인과농부","picker":"림","nth":13,"tries":1,"note":"","pages":512,"height_mm":189,"spine":"assets/spines/298290264.webp","sw":0.1479,"color":"#fafafa","ink":"#221d17","cover":"assets/covers/298290264.webp","notion_url":"https://app.notion.com/p/1a5b55c804e280589416dde018d1dce9"},{"id":26,"notion_id":"198b55c8-04e2-80cf-9444-da770e7443c8","title":"천 개의 파랑","author":"천선란","genre":"장편 소설","status":"sel","kind":"book","date":"2025-02-25","place":"광교 아브뉴프랑","picker":"포","nth":12,"tries":1,"note":"","pages":376,"height_mm":198,"spine":"assets/spines/248956900.webp","sw":0.1187,"color":"#6d9ec4","ink":"#221d17","cover":"assets/covers/248956900.webp","notion_url":"https://app.notion.com/p/198b55c804e280cf9444da770e7443c8"},{"id":27,"notion_id":"198b55c8-04e2-80b0-8115-eea5911dfc4c","title":"철학은 날씨를 바꾼다","author":"서동욱","genre":"인문","status":"sel","kind":"book","date":"2025-02-11","place":"광교 오회초","picker":"포","nth":11,"tries":0,"note":"","pages":344,"height_mm":215,"spine":"assets/spines/331480497.webp","sw":0.0938,"color":"#abb0b3","ink":"#221d17","cover":"assets/covers/331480497.webp","notion_url":"https://app.notion.com/p/198b55c804e280b08115eea5911dfc4c"},{"id":28,"notion_id":"198b55c8-04e2-8081-8bed-f5f52eae2518","title":"그래서 우리는 음악을 듣는다","author":"히사이시 조 , 요로 다케시","genre":"예술/대중문화","status":"sel","kind":"book","date":"2025-01-10","place":"광교역 헤르츠","picker":"포","nth":10,"tries":0,"note":"","pages":272,"height_mm":188,"spine":"assets/spines/328851865.webp","sw":0.0958,"color":"#b8bfdb","ink":"#221d17","cover":"assets/covers/328851865.webp","notion_url":"https://app.notion.com/p/198b55c804e280818bedf5f52eae2518"},{"id":29,"notion_id":"198b55c8-04e2-807b-adbe-e39e8016c04d","title":"강원국의 글쓰기","author":"강원국","genre":"인문","status":"sel","kind":"book","date":"2025-01-10","place":"광교역 헤르츠","picker":"봉","nth":9,"tries":0,"note":"","pages":336,"height_mm":225,"spine":"assets/spines/100441975.webp","sw":0.0833,"color":"#f2f2f1","ink":"#221d17","cover":"assets/covers/100441975.webp","notion_url":"https://app.notion.com/p/198b55c804e2807badbee39e8016c04d"},{"id":30,"notion_id":"198b55c8-04e2-80e0-8f2d-fe8ea7c3119a","title":"소년이 온다","author":"한강","genre":"장편 소설","status":"sel","kind":"book","date":"2024-11-14","place":"영통역 쌤숭","picker":"","nth":8,"tries":0,"note":"한강 노벨상 특집 도서","pages":216,"height_mm":210,"spine":"assets/spines/40869703.webp","sw":0.0604,"color":"#9e6124","ink":"#fff","cover":"assets/covers/40869703.webp","notion_url":"https://app.notion.com/p/198b55c804e280e08f2dfe8ea7c3119a"},{"id":31,"notion_id":"198b55c8-04e2-80b6-b56b-dae33d1a6c40","title":"악마의 계약서는 만기 되지 않는다","author":"리러하","genre":"장편 소설","status":"sel","kind":"book","date":"2024-10-30","place":"아주대","picker":"림","nth":7,"tries":0,"note":"","pages":320,"height_mm":200,"spine":"assets/spines/298853356.webp","sw":0.0958,"color":"#9d999b","ink":"#221d17","cover":"assets/covers/298853356.webp","notion_url":"https://app.notion.com/p/198b55c804e280b6b56bdae33d1a6c40"},{"id":32,"notion_id":"198b55c8-04e2-80cc-8445-fd73e2833a81","title":"대도시의 사랑법","author":"박상영","genre":"단편 소설","status":"sel","kind":"book","date":"2024-10-30","place":"이주대 사랑집","picker":"빅","nth":6,"tries":0,"note":"","pages":376,"height_mm":188,"spine":"assets/spines/364304487.webp","sw":0.1354,"color":"#c80b2f","ink":"#fff","cover":"assets/covers/364304487.webp","notion_url":"https://app.notion.com/p/198b55c804e280cc8445fd73e2833a81"},{"id":33,"notion_id":"198b55c8-04e2-803b-9901-fd219aa6c20c","title":"다정한 것이 살아남는다","author":"브라이언 헤어 , 버네사 우즈","genre":"과학","status":"sel","kind":"book","date":"2024-10-17","place":"숭실대","picker":"빅","nth":5,"tries":0,"note":"","pages":396,"height_mm":195,"spine":"assets/spines/276088365.webp","sw":0.1562,"color":"#dcd1e3","ink":"#221d17","cover":"assets/covers/276088365.webp","notion_url":"https://app.notion.com/p/198b55c804e2803b9901fd219aa6c20c"},{"id":34,"notion_id":"198b55c8-04e2-801f-9545-fdf73fb83bd7","title":"초역 부처의 말","author":"코이케 류노스케","genre":"인문","status":"sel","kind":"book","date":"2024-10-10","place":"수원 봉녕사","picker":"림","nth":4,"tries":0,"note":"","pages":256,"height_mm":188,"spine":"assets/spines/339737027.webp","sw":0.0792,"color":"#d1b592","ink":"#221d17","cover":"assets/covers/339737027.webp","notion_url":"https://app.notion.com/p/198b55c804e2801f9545fdf73fb83bd7"},{"id":35,"notion_id":"198b55c8-04e2-805d-b052-e557b2236858","title":"나는 소망한다 내게 금지된 것을","author":"양귀자","genre":"장편 소설","status":"sel","kind":"book","date":"2024-09-26","place":"미금역","picker":"포","nth":3,"tries":3,"note":"","pages":368,"height_mm":210,"spine":"assets/spines/189365205.webp","sw":0.0917,"color":"#e9e4df","ink":"#221d17","cover":"assets/covers/189365205.webp","notion_url":"https://app.notion.com/p/198b55c804e2805db052e557b2236858"},{"id":36,"notion_id":"198b55c8-04e2-8034-9722-daf2d11140d3","title":"더 머니 북","author":"토스","genre":"경제/경영","status":"sel","kind":"book","date":"2024-09-05","place":"영통역","picker":"봉","nth":2,"tries":1,"note":"","pages":464,"height_mm":225,"spine":"assets/spines/340097859.webp","sw":0.1187,"color":"#a09c9d","ink":"#221d17","cover":"assets/covers/340097859.webp","notion_url":"https://app.notion.com/p/198b55c804e280349722daf2d11140d3"},{"id":37,"notion_id":"5660a7d9-655c-4413-b638-adb34ac00b76","title":"회색인간","author":"김동식","genre":"단편 소설","status":"sel","kind":"book","date":"2024-08-22","place":"판교역","picker":"빅","nth":1,"tries":1,"note":"","pages":356,"height_mm":210,"sw":0.08,"color":"#94958a","ink":"#221d17","cover":"assets/covers/127608044.webp","notion_url":"https://app.notion.com/p/5660a7d9655c4413b638adb34ac00b76"},{"id":38,"notion_id":"413b55c8-04e2-80e5-bdc5-cb50ece09c9d","title":"빵충 사육 준수 사항","author":"김혜영","genre":"호러.공포소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":388,"height_mm":188,"spine":"assets/spines/398726639.webp","sw":0.1042,"color":"#6d746c","ink":"#fff","cover":"assets/covers/398726639.webp","notion_url":"https://app.notion.com/p/413b55c804e280e5bdc5cb50ece09c9d"},{"id":39,"notion_id":"413b55c8-04e2-808c-934f-c29cf8875aba","title":"다크 심리학","author":"다크 사이드 프로젝트","genre":"교양 심리학","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":320,"height_mm":205,"spine":"assets/spines/368442791.webp","sw":0.1021,"color":"#0c0c0c","ink":"#fff","cover":"assets/covers/368442791.webp","notion_url":"https://app.notion.com/p/413b55c804e2808c934fc29cf8875aba"},{"id":40,"notion_id":"413b55c8-04e2-8008-a4a7-d62487d603c0","title":"이 지랄맞음이 쌓여 축제가 되겠지","author":"조승리","genre":"한국에세이","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":240,"height_mm":195,"spine":"assets/spines/336962528.webp","sw":0.0813,"color":"#f7f7d8","ink":"#221d17","cover":"assets/covers/336962528.webp","notion_url":"https://app.notion.com/p/413b55c804e28008a4a7d62487d603c0"},{"id":41,"notion_id":"3ffb55c8-04e2-804a-a924-de69c1c6db4b","title":"이토록 타인이 홀가분해지는 순간","author":"네드라 글로버 타와브","genre":"인간관계","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":272,"height_mm":210,"spine":"assets/spines/401426195.webp","sw":0.075,"color":"#abb0f3","ink":"#221d17","cover":"assets/covers/401426195.webp","notion_url":"https://app.notion.com/p/3ffb55c804e2804aa924de69c1c6db4b"},{"id":42,"notion_id":"3ffb55c8-04e2-803e-ba90-c73fa6391d94","title":"고래","author":"천명관","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":455,"height_mm":223,"spine":"assets/spines/532835.webp","sw":0.0875,"color":"#953b22","ink":"#fff","cover":"assets/covers/532835.webp","notion_url":"https://app.notion.com/p/3ffb55c804e2803eba90c73fa6391d94"},{"id":43,"notion_id":"3ffb55c8-04e2-802e-9c16-d23fe7b83038","title":"테오","author":"앨런 레비","genre":"영미소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":556,"height_mm":210,"spine":"assets/spines/396397936.webp","sw":0.1375,"color":"#e8dccc","ink":"#221d17","cover":"assets/covers/396397936.webp","notion_url":"https://app.notion.com/p/3ffb55c804e2802e9c16d23fe7b83038"},{"id":44,"notion_id":"3ffb55c8-04e2-8066-af1a-e6cbe7af500c","title":"새의 선물","author":"은희경","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":3,"note":"","pages":440,"height_mm":200,"spine":"assets/spines/295486068.webp","sw":0.125,"color":"#63ba88","ink":"#221d17","cover":"assets/covers/295486068.webp","notion_url":"https://app.notion.com/p/3ffb55c804e28066af1ae6cbe7af500c"},{"id":45,"notion_id":"3f5b55c8-04e2-8039-965f-e738d22bcea1","title":"빨강의 자서전","author":"앤 카슨","genre":"기타 국가 소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":256,"height_mm":210,"spine":"assets/spines/353110834.webp","sw":0.0604,"color":"#efa8b2","ink":"#221d17","cover":"assets/covers/353110834.webp","notion_url":"https://app.notion.com/p/3f5b55c804e28039965fe738d22bcea1"},{"id":46,"notion_id":"3d8b55c8-04e2-80ed-ac7d-ec5a57706f9f","title":"13일의 김남우","author":"김동식","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":428,"height_mm":210,"spine":"assets/spines/127611609.webp","sw":0.0792,"color":"#917378","ink":"#fff","cover":"assets/covers/127611609.webp","notion_url":"https://app.notion.com/p/3d8b55c804e280edac7dec5a57706f9f"},{"id":47,"notion_id":"3d8b55c8-04e2-80c4-8e6e-ef9e342fe862","title":"스토너","author":"존 윌리엄스","genre":"영미소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":396,"height_mm":209,"spine":"assets/spines/51001915.webp","sw":0.1062,"color":"#e4ddd1","ink":"#221d17","cover":"assets/covers/51001915.webp","notion_url":"https://app.notion.com/p/3d8b55c804e280c48e6eef9e342fe862"},{"id":48,"notion_id":"3b4b55c8-04e2-80f1-8d97-f67298567b7f","title":"긴긴밤","author":"루리","genre":"국내창작동화","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":144,"height_mm":220,"spine":"assets/spines/263027170.webp","sw":0.0458,"color":"#f3ede5","ink":"#221d17","cover":"assets/covers/263027170.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280f18d97f67298567b7f"},{"id":49,"notion_id":"3b4b55c8-04e2-8028-9929-d8bda8b0cdfd","title":"꽤 낙천적인 아이","author":"원소윤","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":272,"height_mm":188,"spine":"assets/spines/367520137.webp","sw":0.1,"color":"#eff4b3","ink":"#221d17","cover":"assets/covers/367520137.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280289929d8bda8b0cdfd"},{"id":50,"notion_id":"3b4b55c8-04e2-8048-a286-c26b1cccd0f5","title":"우아하고 호쾌한 여자 축구","author":"김혼비","genre":"한국에세이","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":280,"height_mm":201,"spine":"assets/spines/149702269.webp","sw":0.0604,"color":"#5f604b","ink":"#fff","cover":"assets/covers/149702269.webp","notion_url":"https://app.notion.com/p/3b4b55c804e28048a286c26b1cccd0f5"},{"id":51,"notion_id":"3b4b55c8-04e2-8064-8911-fd91147ea399","title":"하루 15분 호르몬 혁명","author":"안철우","genre":"건강에세이/건강정보","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":352,"height_mm":215,"spine":"assets/spines/376841011.webp","sw":0.0958,"color":"#b7cfdd","ink":"#221d17","cover":"assets/covers/376841011.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280648911fd91147ea399"},{"id":52,"notion_id":"3b4b55c8-04e2-80ce-959d-c85650efabbf","title":"설득의 심리학","author":"로버트 치알디니","genre":"자기계발","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":680,"height_mm":210,"spine":"assets/spines/315207577.webp","sw":0.1938,"color":"#ea6510","ink":"#fff","cover":"assets/covers/315207577.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280ce959dc85650efabbf"},{"id":53,"notion_id":"3b4b55c8-04e2-80d8-a530-c757fb502c82","title":"돌이킬 수 있는","author":"문목하","genre":"장편 소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":352,"height_mm":197,"spine":"assets/spines/368186951.webp","sw":0.1083,"color":"#4f5157","ink":"#fff","cover":"assets/covers/368186951.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280d8a530c757fb502c82"},{"id":54,"notion_id":"3b4b55c8-04e2-809e-afa6-ca21e8b24621","title":"그럼 무얼 부르지","author":"박솔뫼","genre":"장편 소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":256,"height_mm":196,"spine":"assets/spines/241293088.webp","sw":0.0833,"color":"#abb7ac","ink":"#221d17","cover":"assets/covers/241293088.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2809eafa6ca21e8b24621"},{"id":55,"notion_id":"3b4b55c8-04e2-803e-b31c-fcdd92cea5bb","title":"사랑은 무한대이외다","author":"박소란","genre":"시/에세이","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":176,"height_mm":188,"spine":"assets/spines/310348193.webp","sw":0.075,"color":"#2ec1c9","ink":"#221d17","cover":"assets/covers/310348193.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2803eb31cfcdd92cea5bb"},{"id":56,"notion_id":"3b4b55c8-04e2-804b-b4a0-c32cc2227c81","title":"일생에 한번은 헌법을 읽어라","author":"이효원","genre":"인문","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":328,"height_mm":225,"spine":"assets/spines/343611289.webp","sw":0.0875,"color":"#f6f5ee","ink":"#221d17","cover":"assets/covers/343611289.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2804bb4a0c32cc2227c81"},{"id":57,"notion_id":"3b4b55c8-04e2-8087-9772-d3f8053099e7","title":"오렌지와 빵칼","author":"청예","genre":"한국 과학소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":192,"height_mm":198,"spine":"assets/spines/397362039.webp","sw":0.0625,"color":"#f8dfc4","ink":"#221d17","cover":"assets/covers/397362039.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280879772d3f8053099e7"},{"id":58,"notion_id":"3b4b55c8-04e2-80e4-ab50-fc2ee9d8c6dd","title":"당신이 누군가를 죽였다","author":"히가시노 게이고","genre":"장편 소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":5,"note":"","pages":432,"height_mm":188,"spine":"assets/spines/366279927.webp","sw":0.1688,"color":"#f3bbb2","ink":"#221d17","cover":"assets/covers/366279927.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280e4ab50fc2ee9d8c6dd"},{"id":59,"notion_id":"3b4b55c8-04e2-8089-bcd4-e2931a79ada6","title":"미드나잇 라이브러리","author":"매트 헤이그","genre":"영미소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":408,"height_mm":205,"spine":"assets/spines/269873776.webp","sw":0.1104,"color":"#4b76ab","ink":"#fff","cover":"assets/covers/269873776.webp","notion_url":"https://app.notion.com/p/3b4b55c804e28089bcd4e2931a79ada6"},{"id":60,"notion_id":"3b4b55c8-04e2-8048-a098-ec1810c092ab","title":"나는 메트로 폴리탄 미술관의 경비원입니다","author":"패트릭 브링리","genre":"외국에세이","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":368,"height_mm":210,"spine":"assets/spines/372311844.webp","sw":0.1062,"color":"#9daf94","ink":"#221d17","cover":"assets/covers/372311844.webp","notion_url":"https://app.notion.com/p/3b4b55c804e28048a098ec1810c092ab"},{"id":61,"notion_id":"3b4b55c8-04e2-80d3-ba0b-e684b9cb9fa7","title":"탯줄은 끊은지 오래인데","author":"김정","genre":"육아/교육 에세이","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":304,"height_mm":200,"spine":"assets/spines/361353231.webp","sw":0.0896,"color":"#d1e4da","ink":"#221d17","cover":"assets/covers/361353231.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280d3ba0be684b9cb9fa7"},{"id":62,"notion_id":"3b4b55c8-04e2-8099-985e-e1379851ab11","title":"암컷들","author":"루시 쿡","genre":"동물 일반","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":496,"height_mm":215,"spine":"assets/spines/315772249.webp","sw":0.1083,"color":"#b8ab83","ink":"#221d17","cover":"assets/covers/315772249.webp","notion_url":"https://app.notion.com/p/3b4b55c804e28099985ee1379851ab11"},{"id":63,"notion_id":"3b4b55c8-04e2-80f4-bff1-f2629503af6a","title":"장미와 나이프","author":"히가시노 게이고","genre":"일본 추리/미스터리소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":348,"height_mm":188,"spine":"assets/spines/365992755.webp","sw":0.1104,"color":"#682e2a","ink":"#fff","cover":"assets/covers/365992755.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280f4bff1f2629503af6a"},{"id":64,"notion_id":"3b4b55c8-04e2-801c-84e6-f30d1fc924bb","title":"경험의 멸종","author":"크리스틴 로젠","genre":"교양 인문학","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":364,"height_mm":215,"spine":"assets/spines/364235991.webp","sw":0.1021,"color":"#c8d5eb","ink":"#221d17","cover":"assets/covers/364235991.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2801c84e6f30d1fc924bb"},{"id":65,"notion_id":"3b4b55c8-04e2-8023-a25b-c894ff464470","title":"엄청나게 시끄럽고 믿을 수 없게 가까운","author":"조너선 사프란 포어","genre":"영미소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":489,"height_mm":210,"spine":"assets/spines/679342.webp","sw":0.0958,"color":"#dcc88a","ink":"#221d17","cover":"assets/covers/679342.webp","notion_url":"https://app.notion.com/p/3b4b55c804e28023a25bc894ff464470"},{"id":66,"notion_id":"3b4b55c8-04e2-8021-9750-e96de42ec2d7","title":"초역 논어","author":"야스토미 아유미","genre":"인문","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":6,"note":"","pages":272,"height_mm":188,"spine":"assets/spines/352231786.webp","sw":0.0813,"color":"#c0cddf","ink":"#221d17","cover":"assets/covers/352231786.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280219750e96de42ec2d7"},{"id":67,"notion_id":"3b4b55c8-04e2-800c-b20b-c34f31567637","title":"눈부신 안부","author":"백수린","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":316,"height_mm":200,"spine":"assets/spines/316886280.webp","sw":0.0875,"color":"#629ccb","ink":"#221d17","cover":"assets/covers/316886280.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2800cb20bc34f31567637"},{"id":68,"notion_id":"3b4b55c8-04e2-80ee-a7b4-dc0a362cc5d6","title":"작별하지 않는다","author":"한강","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":332,"height_mm":200,"spine":"assets/spines/278770576.webp","sw":0.0854,"color":"#f7f8fa","ink":"#221d17","cover":"assets/covers/278770576.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280eea7b4dc0a362cc5d6"},{"id":69,"notion_id":"3b4b55c8-04e2-808c-9287-d44616c8a5f7","title":"이중 하나는 거짓말","author":"김애란","genre":"장편 소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":5,"note":"","pages":240,"height_mm":200,"spine":"assets/spines/344747677.webp","sw":0.0688,"color":"#bbd3c3","ink":"#221d17","cover":"assets/covers/344747677.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2808c9287d44616c8a5f7"},{"id":70,"notion_id":"3b4b55c8-04e2-809c-89c6-d14bfb8ae402","title":"밝은 밤","author":"최은영","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":344,"height_mm":210,"spine":"assets/spines/275419192.webp","sw":0.0938,"color":"#cecfcd","ink":"#221d17","cover":"assets/covers/275419192.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2809c89c6d14bfb8ae402"},{"id":71,"notion_id":"3b4b55c8-04e2-80bb-bbdb-ef289f59ed07","title":"저속노화 마인드셋","author":"정희원","genre":"인문","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":358,"height_mm":221,"sw":0.08,"color":"#786e5f","ink":"#fff","notion_url":"https://app.notion.com/p/3b4b55c804e280bbbbdbef289f59ed07"},{"id":72,"notion_id":"3b4b55c8-04e2-8041-a8e7-e196ecc019d4","title":"절창","author":"구병모","genre":"장편 소설","status":"sel","kind":"book","date":"2026-12-09","place":"정자역","picker":"빈","nth":36,"tries":3,"note":"","pages":352,"height_mm":200,"spine":"assets/spines/371723601.webp","sw":0.1,"color":"#969ebc","ink":"#221d17","cover":"assets/covers/371723601.webp","notion_url":"https://app.notion.com/p/3b4b55c804e28041a8e7e196ecc019d4"},{"id":73,"notion_id":"3b4b55c8-04e2-80a8-ab6e-ec5a0f960745","title":"우리는 마약을 모른다","author":"오후","genre":"교양 인문학","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":324,"height_mm":215,"spine":"assets/spines/311075484.webp","sw":0.0938,"color":"#288c77","ink":"#fff","cover":"assets/covers/311075484.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280a8ab6eec5a0f960745"},{"id":74,"notion_id":"3b4b55c8-04e2-80f0-920a-cfc2f1f1c877","title":"도파미네이션","author":"애나 렘키","genre":"교양 인문학","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":332,"height_mm":218,"spine":"assets/spines/407837269.webp","sw":0.0896,"color":"#e4e3de","ink":"#221d17","cover":"assets/covers/407837269.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280f0920acfc2f1f1c877"},{"id":75,"notion_id":"3b4b55c8-04e2-80f2-bcf9-e74293686bc0","title":"뇌 마케팅의 비밀을 열다","author":"한스-게오르크 호이젤","genre":"마케팅/브랜드","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":332,"height_mm":224,"spine":"assets/spines/336715652.webp","sw":0.0833,"color":"#d5d5d4","ink":"#221d17","cover":"assets/covers/336715652.webp","notion_url":"https://app.notion.com/p/3b4b55c804e280f2bcf9e74293686bc0"},{"id":76,"notion_id":"3b4b55c8-04e2-808c-87c6-c28801ba5da3","title":"말하지 않고 말하기","author":"김정운","genre":"교양 심리학","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"","pages":464,"height_mm":204,"spine":"assets/spines/391826086.webp","sw":0.1354,"color":"#aeaa5d","ink":"#221d17","cover":"assets/covers/391826086.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2808c87c6c28801ba5da3"},{"id":77,"notion_id":"3b4b55c8-04e2-804a-8711-c8a5dbb7312b","title":"두 방문객","author":"김희진","genre":"한국소설","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"","pages":212,"height_mm":188,"spine":"assets/spines/205187731.webp","sw":0.0833,"color":"#b3bac3","ink":"#221d17","cover":"assets/covers/205187731.webp","notion_url":"https://app.notion.com/p/3b4b55c804e2804a8711c8a5dbb7312b"},{"id":78,"notion_id":"2d2b55c8-04e2-8037-9b77-ea04d715d8af","title":"ETF 투자의 모든 것","author":"문일호","genre":"경제/경영","status":"cand","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"빅쮸 픽 도서","pages":320,"height_mm":225,"spine":"assets/spines/368941145.webp","sw":0.0833,"color":"#e8e2d5","ink":"#221d17","cover":"assets/covers/368941145.webp","notion_url":"https://app.notion.com/p/2d2b55c804e280379b77ea04d715d8af"},{"id":79,"notion_id":"3b4b55c8-04e2-8097-a03c-e04a4c672c77","notion_url":"https://app.notion.com/p/3b4b55c804e28097a03ce04a4c672c77","title":"심판","author":"베르나르 베르베르","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"림쮸 읽음","pages":224,"height_mm":188,"spine":"assets/spines/249197029.jpg","sw":0.121,"color":"#6f5b4b","ink":"#fff","cover":"assets/covers/249197029.jpg"},{"id":80,"notion_id":"3b4b55c8-04e2-80f3-9d4d-c10afda5c866","notion_url":"https://app.notion.com/p/3b4b55c804e280f39d4dc10afda5c866","title":"직장 상사 악령 퇴치부","author":"이사구","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"림쮸 읽음","pages":336,"height_mm":188,"spine":"assets/spines/334641692.jpg","sw":0.114,"color":"#5a4a55","ink":"#fff","cover":"assets/covers/334641692.jpg"},{"id":81,"notion_id":"3b4b55c8-04e2-8009-b9f8-c497d841ce62","notion_url":"https://app.notion.com/p/3b4b55c804e28009b9f8c497d841ce62","title":"파과","author":"구병모","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"수빈 읽음","pages":344,"height_mm":188,"spine":"assets/spines/337280601.jpg","sw":0.133,"color":"#4e5a4a","ink":"#fff","cover":"assets/covers/337280601.jpg"},{"id":82,"notion_id":"3b4b55c8-04e2-8080-a87c-cb8e118be9e9","notion_url":"https://app.notion.com/p/3b4b55c804e28080a87ccb8e118be9e9","title":"덧니가 보고싶어","author":"정세랑","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"포도 읽음","pages":228,"height_mm":188,"spine":"assets/spines/214338858.jpg","sw":0.066,"color":"#6b4a44","ink":"#fff","cover":"assets/covers/214338858.jpg"},{"id":83,"notion_id":"3b4b55c8-04e2-8098-96d9-dbcf60178ddb","notion_url":"https://app.notion.com/p/3b4b55c804e2809896d9dbcf60178ddb","title":"아버지의 해방일지","author":"정지아","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"림쮸 읽음","pages":268,"height_mm":188,"spine":"assets/spines/300485187.jpg","sw":0.087,"color":"#535b66","ink":"#fff","cover":"assets/covers/300485187.jpg"},{"id":84,"notion_id":"3b4b55c8-04e2-8020-a860-d3a9e842226a","notion_url":"https://app.notion.com/p/3b4b55c804e28020a860d3a9e842226a","title":"급류","author":"정대건","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":3,"note":"포도, 림쮸 읽음","pages":300,"height_mm":188,"spine":"assets/spines/307692409.jpg","sw":0.113,"color":"#73564a","ink":"#fff","cover":"assets/covers/307692409.jpg"},{"id":85,"notion_id":"3b4b55c8-04e2-8085-b8f8-d4cd895b04e7","notion_url":"https://app.notion.com/p/3b4b55c804e28085b8f8d4cd895b04e7","title":"우리가 빛의 속도로 갈 수 없다면","author":"김초엽","genre":"단편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"돌땡 읽음","pages":344,"height_mm":198,"spine":"assets/spines/193591681.jpg","sw":0.122,"color":"#4a5560","ink":"#fff","cover":"assets/covers/193591681.jpg"},{"id":86,"notion_id":"3b4b55c8-04e2-8048-841b-d5e6268f7cbe","notion_url":"https://app.notion.com/p/3b4b55c804e28048841bd5e6268f7cbe","title":"첫 여름 완주","author":"김금희","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":2,"note":"포도 읽음","pages":224,"height_mm":182,"spine":"assets/spines/362755853.jpg","sw":0.074,"color":"#5f5560","ink":"#fff","cover":"assets/covers/362755853.jpg"},{"id":87,"notion_id":"3b4b55c8-04e2-804a-9b9c-dd0f57fdd253","notion_url":"https://app.notion.com/p/3b4b55c804e2804a9b9cdd0f57fdd253","title":"달과 6펜스","author":"서머싯 몸","genre":"장편 소설","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"수빈 읽음","pages":376,"height_mm":225,"spine":"assets/spines/237763.jpg","sw":0.077,"color":"#6a5a3f","ink":"#fff","cover":"assets/covers/237763.jpg"},{"id":88,"notion_id":"3b4b55c8-04e2-80c5-8300-d61ceae7b9ad","notion_url":"https://app.notion.com/p/3b4b55c804e280c58300d61ceae7b9ad","title":"빅터 프랭클의 죽음의 수용소에서","author":"빅터 프랭클","genre":"인문","status":"out","kind":"book","date":null,"place":"","picker":"","nth":null,"tries":1,"note":"빅쮸 읽음","pages":264,"height_mm":206,"spine":"assets/spines/382243812.jpg","sw":0.082,"color":"#56504a","ink":"#fff","cover":"assets/covers/382243812.jpg"}]"""

SEED = json.loads(SEED_JSON)

# 노션 '북숭이 활동일지' 본문에서 내려받은 실제 모임 활동 사진 (책 id → 번들 사진 경로)
PHOTO_SEED_RAW = {"1": ["assets/photos/1-1.jpg"], "2": ["assets/photos/2-1.jpg"], "3": ["assets/photos/3-1.jpg"], "4": ["assets/photos/4-1.jpg", "assets/photos/4-2.jpg"], "5": ["assets/photos/5-1.jpg"], "6": ["assets/photos/6-1.jpg"], "7": ["assets/photos/7-1.jpg"], "8": ["assets/photos/8-1.jpg"], "9": ["assets/photos/9-1.jpg"], "10": ["assets/photos/10-1.jpg"], "11": ["assets/photos/11-1.jpg", "assets/photos/11-2.jpg"], "12": ["assets/photos/12-1.jpg", "assets/photos/12-2.jpg"], "13": ["assets/photos/13-1.jpg"], "14": ["assets/photos/14-1.jpg"], "15": ["assets/photos/15-1.jpg"], "16": ["assets/photos/16-1.jpg"], "17": ["assets/photos/17-1.jpg"], "18": ["assets/photos/18-1.jpg"], "19": ["assets/photos/19-1.jpg"], "20": ["assets/photos/20-1.jpg"], "21": ["assets/photos/21-1.jpg", "assets/photos/21-2.jpg"], "22": ["assets/photos/22-1.jpg"], "23": ["assets/photos/23-1.jpg", "assets/photos/23-2.jpg"], "24": ["assets/photos/24-1.jpg"], "25": ["assets/photos/25-1.jpg"], "26": ["assets/photos/26-1.jpg"], "27": ["assets/photos/27-1.jpg"], "28": ["assets/photos/28-1.jpg"], "29": ["assets/photos/29-1.jpg"], "30": ["assets/photos/30-1.jpg"], "31": ["assets/photos/31-1.jpg"], "32": ["assets/photos/32-1.jpg"], "33": ["assets/photos/33-1.jpg"], "34": ["assets/photos/34-1.jpg", "assets/photos/34-2.jpg"], "35": ["assets/photos/35-1.jpg"], "36": ["assets/photos/36-1.jpg"], "37": ["assets/photos/37-1.jpg", "assets/photos/37-2.jpg"], "72": ["assets/photos/72-1.jpg"]}
PHOTO_SEED = {int(k): v for k, v in PHOTO_SEED_RAW.items()}

DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data"
)
IMG_DIR = os.path.join(DATA_DIR, "aladin")
CACHE_PATH = os.path.join(DATA_DIR, "aladin_cache.json")

# ---- 보기 전용 웹 링크용 인라인 그림 ---------------------------------------
# 링크에서는 api/img/... 를 부를 수 없으므로, DATA_DIR/aladin 에만 있는 새 책들의
# 표지·책등을 작은 data:image/jpeg 로 payload 에 함께 담아 내려보낸다.
INLINE_DIR = os.path.join(DATA_DIR, "inline")
INLINE_COVER_PX = 160    # 표지 긴 변(px)
INLINE_COVER_Q = 64
INLINE_SPINE_W = 28      # 책등 폭(px)
INLINE_SPINE_H = 240     # 책등 높이(px)
INLINE_SPINE_Q = 65
INLINE_MAX_BYTES = 175000  # 응답 전체(json.dumps) 상한
INLINE_KEY = "c%dq%ds%dx%dq%d" % (INLINE_COVER_PX, INLINE_COVER_Q,
                                  INLINE_SPINE_W, INLINE_SPINE_H, INLINE_SPINE_Q)


def _inline_target(path):
    """api/img/... 를 가리키는 그림만 인라인 대상(번들·아틀라스 그림은 그대로)."""
    return bool(path) and str(path).startswith("api/img/")


def _inline_make(src, kind):
    """그림 파일 → 작은 data:image/jpeg 문자열."""
    import io
    if Image is None:
        return None
    try:
        im = Image.open(src)
        im.load()
        if im.mode != "RGB":
            bg = Image.new("RGB", im.size, (255, 255, 255))
            rgba = im.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            im = bg
    except Exception:
        return None
    try:
        if kind == "s":
            im = im.resize((INLINE_SPINE_W, INLINE_SPINE_H), Image.LANCZOS)
            q = INLINE_SPINE_Q
        else:
            w, h = im.size
            if not w or not h:
                return None
            if w >= h:
                size = (INLINE_COVER_PX, max(1, round(h * INLINE_COVER_PX / w)))
            else:
                size = (max(1, round(w * INLINE_COVER_PX / h)), INLINE_COVER_PX)
            im = im.resize(size, Image.LANCZOS)
            q = INLINE_COVER_Q
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    except Exception:
        return None
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _inline_data(path, kind):
    """한 장의 data URL — DATA_DIR/inline 에 캐시하고, 원본이 바뀌면 다시 만든다."""
    name = str(path or "").split("/")[-1]
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,90}$", name):
        return None
    src = os.path.join(IMG_DIR, name)
    try:
        st = os.stat(src)
    except OSError:
        return None
    if st.st_size < 200:
        return None
    cache = os.path.join(INLINE_DIR, "%s.%s.%s.txt" % (name, kind, INLINE_KEY))
    try:
        if os.path.getmtime(cache) >= st.st_mtime:
            with open(cache, encoding="ascii") as f:
                data = f.read().strip()
            if data.startswith("data:image/jpeg;base64,"):
                return data
    except OSError:
        pass
    data = _inline_make(src, kind)
    if not data:
        return None
    try:
        os.makedirs(INLINE_DIR, exist_ok=True)
        tmp = "%s.%d.tmp" % (cache, os.getpid())
        with open(tmp, "w", encoding="ascii") as f:
            f.write(data)
        os.replace(tmp, cache)
    except OSError:
        pass
    return data


def _attach_inline(data):
    """books 중 api/img/... 를 쓰는 책에 cover_data / spine_data 를 붙인다.
    응답이 INLINE_MAX_BYTES 를 넘으면 오래 전에 더한 책부터 data 를 빼고 경로만 남긴다."""
    books = data.get("books") or []
    targets = [b for b in books
               if _inline_target(b.get("cover")) or _inline_target(b.get("spine"))]
    if not targets or Image is None:
        return data
    added = []
    for b in targets:
        got = []
        if _inline_target(b.get("cover")):
            d = _inline_data(b.get("cover"), "c")
            if d:
                b["cover_data"] = d
                got.append("cover_data")
        if _inline_target(b.get("spine")):
            d = _inline_data(b.get("spine"), "s")
            if d:
                b["spine_data"] = d
                got.append("spine_data")
        if got:
            added.append((b, got))
    if not added:
        return data

    def _size():
        return len(json.dumps(data))

    if _size() > INLINE_MAX_BYTES:
        for b, got in sorted(added, key=lambda x: (x[0].get("id") or 0)):
            for k in got:
                b.pop(k, None)
            if _size() <= INLINE_MAX_BYTES:
                break
    return data

DEFAULT_PAGES = 280
DEFAULT_HEIGHT = 200

COLS = (
    "id", "notion_id", "notion_url", "title", "author", "genre", "status",
    "kind", "date", "place", "picker", "nth", "tries", "note", "pages",
    "height_mm", "spine", "sw", "color", "ink", "cover", "cand_rounds",
    "photos",
)

DDL = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY,
    notion_id TEXT,
    notion_url TEXT,
    title TEXT NOT NULL,
    author TEXT DEFAULT '',
    genre TEXT DEFAULT '',
    status TEXT NOT NULL,
    kind TEXT DEFAULT 'book',
    date TEXT,
    place TEXT DEFAULT '',
    picker TEXT DEFAULT '',
    nth INTEGER,
    tries INTEGER DEFAULT 0,
    note TEXT DEFAULT '',
    pages INTEGER,
    height_mm INTEGER,
    spine TEXT,
    sw REAL DEFAULT 0.08,
    color TEXT DEFAULT '#8a7f6d',
    ink TEXT DEFAULT '#fff',
    cover TEXT,
    cand_rounds TEXT,
    photos TEXT DEFAULT '[]',
    created_at TEXT DEFAULT (datetime('now'))
)
"""

KV_DDL = "CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)"

# 노션 반영 대기열 — 미니앱에서 저장한 변경을 매일 자정 예약 작업이 읽어 간다
SYNC_DDL = """
CREATE TABLE IF NOT EXISTS sync_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_type TEXT NOT NULL,
    book_id INTEGER,
    payload_json TEXT,
    created_at TEXT DEFAULT (datetime('now','localtime')),
    synced_at TEXT
)
"""


def _sync_table(con):
    con.execute(SYNC_DDL)
    return con


def queue_sync(con, action_type, book_id, payload_extra=None):
    """변경 내역을 대기열에 쌓는다. payload에는 그 시점의 책 스냅샷과 부가 정보를 담는다."""
    _sync_table(con)
    snap = _book_dict(con, book_id) if book_id is not None else None
    body = {"book": snap}
    if payload_extra:
        body.update(payload_extra)
    cur = con.execute(
        "INSERT INTO sync_queue (action_type, book_id, payload_json) VALUES (?,?,?)",
        (action_type, book_id, json.dumps(body, ensure_ascii=False)))
    return cur.lastrowid


def connect():
    """스키마 보정 + 노션 동기화(빠진 책 넣기, notion_url 채우기)."""
    os.makedirs(DATA_DIR, exist_ok=True)
    con = sqlite3.connect(os.path.join(DATA_DIR, "books.db"), timeout=10)
    con.row_factory = sqlite3.Row
    con.execute(DDL)
    con.execute(SYNC_DDL)
    have = {r[1] for r in con.execute("PRAGMA table_info(books)")}
    for col in ("notion_id", "notion_url", "cand_rounds", "photos"):
        if col not in have:
            con.execute("ALTER TABLE books ADD COLUMN %s TEXT" % col)
    ids = {r[0] for r in con.execute("SELECT id FROM books")}
    insert = "INSERT INTO books (%s) VALUES (%s)" % (
        ",".join(COLS), ",".join("?" * len(COLS)))
    for b in SEED:
        if b["id"] not in ids:
            con.execute(insert, [b.get(c) for c in COLS])
        elif b.get("notion_url"):
            con.execute(
                "UPDATE books SET notion_id=COALESCE(notion_id,?),"
                " notion_url=COALESCE(notion_url,?) WHERE id=?",
                (b.get("notion_id"), b.get("notion_url"), b["id"]))
    # 노션에서 내려받은 활동 사진은 '아직 사진이 없는 책'에만 붙인다 (사용자가 올린 사진을 덮지 않게)
    for bid, paths in PHOTO_SEED.items():
        con.execute(
            "UPDATE books SET photos=? WHERE id=? AND"
            " (photos IS NULL OR photos='' OR photos='[]')",
            (json.dumps(paths, ensure_ascii=False), bid))
    con.commit()
    return con


def photo_list(value):
    """books.photos(JSON 문자열) → 경로 리스트"""
    if not value:
        return []
    if isinstance(value, list):
        return [p for p in value if p]
    try:
        arr = json.loads(value)
    except Exception:
        return []
    return [p for p in arr if p] if isinstance(arr, list) else []


def all_books(con):
    cur = con.execute(
        "SELECT %s FROM books ORDER BY CASE WHEN nth IS NULL THEN 1 ELSE 0 END, nth, id"
        % ",".join(COLS))
    out = []
    for r in cur.fetchall():
        d = dict(r)
        d["photos"] = photo_list(d.get("photos"))
        out.append(d)
    return out


def kv_get(con, key):
    con.execute(KV_DDL)
    row = con.execute("SELECT v FROM kv WHERE k=?", (key,)).fetchone()
    if not row:
        return None
    try:
        return json.loads(row[0])
    except Exception:
        return None


def kv_set(con, key, value):
    con.execute(KV_DDL)
    con.execute(
        "INSERT INTO kv (k, v) VALUES (?, ?) "
        "ON CONFLICT(k) DO UPDATE SET v=excluded.v",
        (key, json.dumps(value, ensure_ascii=False)))


def payload(con, **extra):
    books = all_books(con)
    sel = [b for b in books if b["status"] == "sel" and b["kind"] == "book"]
    cand = [b for b in books if b["status"] == "cand" and b["kind"] == "book"]
    out = [b for b in books if b["status"] == "out"]
    data = {
        "books": books,
        "meta": {
            "sel": len(sel),
            "cand": len(cand),
            "out": len(out),
            "years": sorted({b["date"][:4] for b in sel if b["date"]}, reverse=True),
            "genres": sorted({b["genre"] for b in cand if b["genre"]}),
            "notion_genres": NOTION_GENRES,
            "notion_pickers": NOTION_PICKERS,
        },
        "roulette": kv_get(con, "latest_roulette_result"),
    }
    data.update(extra)
    return _attach_inline(data)


def _book_dict(con, bid):
    row = con.execute("SELECT %s FROM books WHERE id=?" % ",".join(COLS),
                      (bid,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["photos"] = photo_list(d.get("photos"))
    return d


@app.get("/api/load")
def load():
    con = connect()
    try:
        return jsonify(payload(con))
    finally:
        con.close()


@app.get("/api/aladin/search")
def aladin_search_api():
    """제목으로 알라딘을 찾아 '이 책이 맞나요?' 후보 목록을 돌려준다."""
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify(ok=False, error="책 제목을 입력해 주세요."), 400
    try:
        items = aladin_candidates(q, limit=5)
    except Exception:
        items = []
    return jsonify(ok=True, items=items)


@app.post("/api/books")
def add_book():
    body = request.get_json(silent=True) or {}
    item_id = str(body.get("aladin_item_id") or "").strip()
    manual = bool(body.get("manual"))
    title = (body.get("title") or "").strip()
    author = (body.get("author") or "").strip()
    genre = (body.get("genre") or "").strip()

    match = {}
    if item_id:
        match = aladin_item(item_id) or {}
        if not match.get("matched"):
            return jsonify(ok=False,
                           error="알라딘에서 그 책을 찾지 못했어요. 직접 입력으로 등록해 주세요."), 400
        title = match.get("title") or title
        author = author or match.get("author") or ""
        genre = genre or match.get("genre") or ""
    elif title:
        found = aladin_lookup(title, author)
        # 직접 입력이라도 제목이 알라딘과 정확히 맞으면 빈 저자·장르를 채워 준다
        if found.get("matched") and (not manual or found.get("exact")):
            match = found
            if not manual:
                title = found.get("title") or title
            author = author or found.get("author") or ""
            genre = genre or found.get("genre") or ""
    if not title:
        return jsonify(ok=False, error="제목을 입력해 주세요."), 400

    pages = match.get("pages") or DEFAULT_PAGES
    height = match.get("height_mm") or DEFAULT_HEIGHT
    sw = match.get("sw") or 0.09
    cover = match.get("cover")
    spine = match.get("spine")

    con = connect()
    try:
        nxt = con.execute("SELECT COALESCE(MAX(id),0)+1 FROM books").fetchone()[0]
        con.execute(
            "INSERT INTO books (id,title,author,genre,status,kind,tries,note,pages,"
            "height_mm,spine,sw,color,ink,cover) VALUES (?,?,?,?,'cand','book',0,'',"
            "?,?,?,?,'#8a7f6d','#fff',?)",
            (nxt, title, author, genre, pages, height, spine, sw, cover),
        )
        queue_sync(con, "add", nxt, {"matched": bool(match.get("matched"))})
        con.commit()
        row = con.execute("SELECT %s FROM books WHERE id=?" % ",".join(COLS),
                          (nxt,)).fetchone()
        return jsonify(payload(con, ok=True, added=dict(row),
                               matched=bool(match.get("matched"))))
    finally:
        con.close()


@app.post("/api/move")
def move():
    body = request.get_json(silent=True) or {}
    try:
        bid = int(body.get("id"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="책을 찾을 수 없습니다."), 400
    con = connect()
    try:
        row = con.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
        if not row:
            return jsonify(ok=False, error="책을 찾을 수 없습니다."), 404
        status = body.get("status") or row["status"]
        if status not in ("sel", "cand", "out"):
            return jsonify(ok=False, error="상태가 올바르지 않습니다."), 400
        # 활동 사진이 담긴 모임 도서는 보관 기록이라서 후보/탈락으로 되돌릴 수 없다
        if (row["status"] == "sel" and status in ("cand", "out")
                and photo_list(row["photos"])):
            return jsonify(
                ok=False,
                error="활동 사진이 담긴 모임 도서는 상태를 바꿀 수 없어요"), 400
        date = body.get("date", row["date"])
        place = body.get("place", row["place"])
        picker = body.get("picker", row["picker"])
        note = body.get("note", row["note"])
        genre = body.get("genre", row["genre"])
        nth = row["nth"]
        if status == "sel":
            taken = [r[0] for r in con.execute(
                "SELECT nth FROM books WHERE status='sel' AND kind='book' AND id<>?",
                (bid,))]
            if nth is None or nth in taken:
                nth = con.execute(
                    "SELECT COALESCE(MAX(nth),0)+1 FROM books WHERE status='sel' AND kind='book'"
                ).fetchone()[0]
        elif status == "cand":
            nth = None
            date = None
        # out: 순번과 모임 기록은 그대로 두어 되돌릴 때 자리를 지킨다
        con.execute(
            "UPDATE books SET status=?, nth=?, date=?, place=?, picker=?, note=?, genre=?"
            " WHERE id=?",
            (status, nth, date or None, place or "", picker or "", note or "", genre or "", bid),
        )
        queue_sync(con, "move", bid, {
            "from": row["status"], "to": status,
            "changes": {"status": status, "nth": nth, "date": date or None,
                        "place": place or "", "picker": picker or "",
                        "note": note or "", "genre": genre or ""},
        })
        con.commit()
        return jsonify(ok=True, **payload(con))
    finally:
        con.close()


@app.post("/api/roulette/confirm")
def roulette_confirm():
    """회차 확정: 선정 책은 다음 회차로, 함께 고른 후보들은 도전 기록 누적."""
    body = request.get_json(silent=True) or {}
    try:
        winner_id = int(body.get("winner_id"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="선정할 책을 찾을 수 없습니다."), 400
    raw = body.get("participant_ids") or []
    participants = []
    for v in raw:
        try:
            pid = int(v)
        except (TypeError, ValueError):
            continue
        if pid != winner_id and pid not in participants:
            participants.append(pid)
    date = body.get("date") or None
    place = (body.get("place") or "").strip()
    picker = (body.get("picker") or "").strip()
    note = (body.get("note") or "").strip()
    con = connect()
    try:
        win = con.execute("SELECT * FROM books WHERE id=?", (winner_id,)).fetchone()
        if not win:
            return jsonify(ok=False, error="선정할 책을 찾을 수 없습니다."), 404
        nth = con.execute(
            "SELECT COALESCE(MAX(nth),0)+1 FROM books WHERE status='sel' AND kind='book'"
        ).fetchone()[0]
        con.execute(
            "UPDATE books SET status='sel', nth=?, date=?, place=?, picker=?, note=? "
            "WHERE id=?",
            (nth, date, place or win["place"] or "", picker, note or win["note"] or "",
             winner_id))
        tag = "#%d 후보" % nth
        bumped, skipped = [], []
        for pid in participants:
            row = con.execute("SELECT status, tries, cand_rounds FROM books WHERE id=?",
                              (pid,)).fetchone()
            if not row or row["status"] == "sel":
                skipped.append(pid)
                continue
            prev = row["cand_rounds"] or ""
            tags = [t.strip() for t in prev.split(",") if t.strip()]
            if tag not in tags:
                tags.append(tag)
            con.execute(
                "UPDATE books SET tries=COALESCE(tries,0)+1, cand_rounds=? WHERE id=?",
                (", ".join(tags), pid))
            bumped.append(pid)
        result = {
            "nth": nth,
            "round": nth,
            "winner": _book_dict(con, winner_id),
            "participants": [_book_dict(con, pid) for pid in participants],
            "bumped": bumped,
            "skipped": skipped,
            "date": date,
            "place": place,
            "picker": picker,
            "confirmed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        kv_set(con, "latest_roulette_result", result)
        queue_sync(con, "roulette", winner_id, {"result": result})
        con.commit()
        return jsonify(payload(con, ok=True, result=result))
    finally:
        con.close()


@app.get("/api/roulette/latest")
def roulette_latest():
    con = connect()
    try:
        return jsonify(ok=True, result=kv_get(con, "latest_roulette_result"))
    finally:
        con.close()


@app.get("/api/sync/pending")
def sync_pending():
    """자정 예약 작업이 읽어 가는 미동기화 변경 내역."""
    con = connect()
    try:
        _sync_table(con)
        rows = con.execute(
            "SELECT id, action_type, book_id, payload_json, created_at"
            " FROM sync_queue WHERE synced_at IS NULL ORDER BY id").fetchall()
        items = []
        for r in rows:
            try:
                p = json.loads(r["payload_json"] or "{}")
            except Exception:
                p = {}
            items.append({"id": r["id"], "action_type": r["action_type"],
                          "book_id": r["book_id"], "created_at": r["created_at"],
                          "payload": p})
        max_id = con.execute("SELECT COALESCE(MAX(id),0) FROM sync_queue").fetchone()[0]
        return jsonify(ok=True, pending=len(items), items=items, max_id=max_id)
    finally:
        con.close()


@app.post("/api/sync/ack")
def sync_ack():
    """처리한 id 목록(또는 max_id)을 받아 synced_at을 기록한다."""
    body = request.get_json(silent=True) or {}
    con = connect()
    try:
        _sync_table(con)
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        cur = None
        ids = []
        for v in (body.get("ids") or []):
            try:
                ids.append(int(v))
            except (TypeError, ValueError):
                continue
        if ids:
            marks = ",".join("?" * len(ids))
            cur = con.execute(
                "UPDATE sync_queue SET synced_at=? WHERE synced_at IS NULL"
                " AND id IN (" + marks + ")", [now] + ids)
        elif body.get("max_id") is not None:
            try:
                upto = int(body.get("max_id"))
            except (TypeError, ValueError):
                return jsonify(ok=False, error="max_id가 올바르지 않습니다."), 400
            cur = con.execute(
                "UPDATE sync_queue SET synced_at=? WHERE synced_at IS NULL AND id<=?",
                (now, upto))
        else:
            return jsonify(ok=False, error="ids 또는 max_id가 필요합니다."), 400
        con.commit()
        left = con.execute(
            "SELECT COUNT(*) FROM sync_queue WHERE synced_at IS NULL").fetchone()[0]
        return jsonify(ok=True, acked=cur.rowcount if cur else 0, remaining=left)
    finally:
        con.close()


@app.post("/api/sync/link")
def sync_link():
    """노션에 새로 만든 페이지의 notion_id/notion_url을 책에 붙인다."""
    body = request.get_json(silent=True) or {}
    try:
        bid = int(body.get("book_id"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="book_id가 필요합니다."), 400
    nid = (body.get("notion_id") or "").strip()
    nurl = (body.get("notion_url") or "").strip()
    con = connect()
    try:
        if not con.execute("SELECT 1 FROM books WHERE id=?", (bid,)).fetchone():
            return jsonify(ok=False, error="책을 찾을 수 없습니다."), 404
        con.execute("UPDATE books SET notion_id=?, notion_url=? WHERE id=?",
                    (nid or None, nurl or None, bid))
        con.commit()
        return jsonify(ok=True, book=_book_dict(con, bid))
    finally:
        con.close()


@app.get("/api/photo/<path:name>")
def photo(name):
    """앱에서 올린 활동 사진 — DATA_DIR/photos 에서 서빙"""
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,90}$", name or ""):
        return ("not found", 404)
    try:
        return send_from_directory(os.path.join(DATA_DIR, "photos"), name,
                                   max_age=604800)
    except Exception:
        return ("not found", 404)


MAX_UPLOAD_BYTES = 12 * 1024 * 1024


def _save_upload(bid, idx, data):
    """업로드 바이트를 900px JPEG 로 다듬어 저장하고 경로를 돌려준다."""
    import io
    if len(data) > MAX_UPLOAD_BYTES:
        return None
    if Image is not None:
        try:
            im = Image.open(io.BytesIO(data))
            im.load()
        except Exception:
            return None
        try:
            from PIL import ImageOps
            im = ImageOps.exif_transpose(im)
        except Exception:
            pass
        if im.mode != "RGB":
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                rgba = im.convert("RGBA")
                bg.paste(rgba, mask=rgba.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
        w, h = im.size
        scale = min(1.0, 900.0 / max(w, h))
        if scale < 1.0:
            im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))),
                           Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=82, optimize=True, progressive=True)
        data = buf.getvalue()
    elif not (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"):
        return None
    folder = os.path.join(DATA_DIR, "photos")
    os.makedirs(folder, exist_ok=True)
    name = "%d-%s-%02d.jpg" % (bid, time.strftime("%Y%m%d%H%M%S"), idx)
    with open(os.path.join(folder, name), "wb") as f:
        f.write(data)
    return "api/photo/" + name


@app.post("/api/books/<int:bid>/photos")
def add_photos(bid):
    """책 상세에서 올린 활동 사진 — DATA_DIR/photos 에 저장하고 책에 붙인다."""
    body = request.get_json(silent=True) or {}
    imgs = body.get("images")
    if not isinstance(imgs, list) or not imgs:
        return jsonify(ok=False, error="올릴 사진이 없습니다."), 400
    con = connect()
    try:
        row = con.execute("SELECT * FROM books WHERE id=?", (bid,)).fetchone()
        if not row:
            return jsonify(ok=False, error="책을 찾을 수 없습니다."), 404
        if not (row["status"] == "sel" or row["kind"] == "event"):
            return jsonify(ok=False,
                           error="선정된 모임 도서에만 활동 사진을 올릴 수 있어요."), 400
        saved = []
        skipped = 0
        for i, item in enumerate(imgs[:12]):
            if not isinstance(item, str):
                skipped += 1
                continue
            m = re.match(r"^data:image/[A-Za-z0-9.+-]+;base64,(.*)$", item, re.S)
            payload_b64 = m.group(1) if m else item
            try:
                data = base64.b64decode(payload_b64, validate=False)
            except Exception:
                skipped += 1
                continue
            path = _save_upload(bid, i + 1, data)
            if path:
                saved.append(path)
            else:
                skipped += 1
        if not saved:
            return jsonify(ok=False, error="사진을 읽지 못했어요. 다른 사진으로 다시 시도해 주세요."), 400
        photos = photo_list(row["photos"]) + saved
        con.execute("UPDATE books SET photos=? WHERE id=?",
                    (json.dumps(photos, ensure_ascii=False), bid))
        queue_sync(con, "add_photos", bid, {
            "added": saved,
            "photos": photos,
            "note": "미니앱 책 상세에서 활동 사진을 올림 — 노션 활동일지 본문에도 같은 사진을 넣어 주세요",
        })
        con.commit()
        return jsonify(ok=True, added=saved, skipped=skipped, **payload(con))
    finally:
        con.close()


@app.get("/api/img/<path:name>")
def img(name):
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,90}$", name or ""):
        return ("not found", 404)
    try:
        return send_from_directory(IMG_DIR, name, max_age=604800)
    except Exception:
        return ("not found", 404)


# ---------------------------------------------------------------- 알라딘 매칭

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/121.0 Safari/537.36")
ALADIN = "https://www.aladin.co.kr"

# 노션 '북숭이 활동일지' DB의 select 옵션 그대로 — 화면의 선택지는 이 목록으로 고정한다
NOTION_PICKERS = ["림", "빅", "봉", "포", "롱", "채", "은기", "빈", "돌"]
NOTION_GENRES = ["단편 소설", "장편 소설", "경제/경영", "인문", "과학",
                 "예술/대중문화", "시/에세이", "정치/사회", "자기계발"]

# 알라딘의 계층 분류를 노션 장르 enum으로 줄인다 (목록에 없으면 그 이름을 새 장르로 넘긴다)
GENRE_RULES = [
    ("단편 소설", ("단편",)),
    ("장편 소설", ("장편", "소설", "희곡")),
    ("시/에세이", ("시집", "한국시", "외국시", "현대시", "고전시", "시/희곡", "시", "에세이")),
    ("인문", ("인문", "철학", "역사", "교양", "신화", "종교", "언어")),
    ("경제/경영", ("경제", "경영", "투자", "재테크", "마케팅", "주식", "부동산")),
    ("자기계발", ("자기계발", "성공", "처세", "인간관계", "화술")),
    ("정치/사회", ("사회", "정치", "법", "시사", "사회과학")),
    ("과학", ("과학", "공학", "기술", "의학", "수학", "컴퓨터", "프로그래밍", "IT")),
    ("예술/대중문화", ("예술", "대중문화", "음악", "미술", "사진", "디자인")),
]


def _norm(s):
    return re.sub(r"[^0-9a-z가-힣]", "", (s or "").lower())


def _map_genre(names):
    """['소설/시/희곡', '한국소설'] → '장편 소설' 처럼 노션 장르 enum으로 매핑.
    규칙에 없는 분류는 그 이름을 그대로 돌려 화면에서 '새 장르'로 이어지게 한다."""
    if not names:
        return ""
    for target in ([names[-1]] + list(reversed(names[:-1]))):
        for label, keys in GENRE_RULES:
            for k in keys:
                if k in target:
                    return label
    return names[-1].strip() or names[0].strip()


def _img_ratio(data):
    """이미지 가로/세로 비율 (PIL 없이 헤더만 읽는다)."""
    try:
        if data[:2] == b"\xff\xd8":
            i = 2
            while i < len(data) - 9:
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                              0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return (w / h) if h else None
                seg = struct.unpack(">H", data[i + 2:i + 4])[0]
                i += 2 + seg
        elif data[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", data[16:24])
            return (w / h) if h else None
    except Exception:
        return None
    return None


def _local(path):
    """'api/img/x.jpg' → 실제 파일 경로."""
    if not path:
        return None
    name = path.split("/")[-1]
    return os.path.join(IMG_DIR, name)


def _img_exists(path):
    p = _local(path)
    return bool(p and os.path.exists(p) and os.path.getsize(p) > 600)


def _save_img(url, name, deadline):
    import requests
    left = min(4.0, deadline - time.monotonic())
    if left <= 0.4 or not url or "image.aladin.co.kr" not in url:
        return None
    try:
        r = requests.get(url, timeout=left,
                         headers={"User-Agent": UA, "Referer": ALADIN + "/"})
        if r.status_code != 200 or len(r.content) < 600:
            return None
        os.makedirs(IMG_DIR, exist_ok=True)
        with open(os.path.join(IMG_DIR, name), "wb") as f:
            f.write(r.content)
        return ("api/img/" + name), r.content
    except Exception:
        return None


def _aladin_search(title, author, deadline):
    import requests
    left = min(4.5, deadline - time.monotonic())
    if left <= 0.5:
        return []
    q = title.strip() + ((" " + author.strip()) if author.strip() else "")
    r = requests.get(ALADIN + "/search/wsearchresult.aspx",
                     params={"SearchTarget": "Book", "SearchWord": q},
                     timeout=left, headers={"User-Agent": UA})
    html = r.text
    blocks = re.findall(
        r'<div class="ss_book_box" itemId="(\d+)">(.*?)(?=<div class="ss_book_box"|</form>)',
        html, re.S)
    rows = []
    for item_id, blk in blocks:
        t = re.search(r'class="bo3">(.*?)</a>', blk, re.S)
        a = re.search(r'AuthorSearch=([^@"]+)@', blk)
        sp = re.search(r'src="([^"]*SpineShelf/[^"]+)"', blk)
        cv = (re.search(r'class="front_cover"[^>]*src="([^"]+)"', blk)
              or re.search(r'src="([^"]*cover200/[^"]+)"', blk))
        rows.append({
            "item_id": item_id,
            "title": re.sub(r"<[^>]+>", "", t.group(1)).strip() if t else "",
            "author": (a.group(1) or "").strip() if a else "",
            "spine_url": sp.group(1) if sp else None,
            "cover_url": cv.group(1) if cv else None,
        })
    return rows


def _aladin_pick(rows, title, author):
    qt, qa = _norm(title), _norm(author)
    best, best_score = None, 0
    for r in rows:
        nt, na = _norm(r["title"]), _norm(r["author"])
        if not nt:
            continue
        if nt == qt:
            score = 5
        elif nt.startswith(qt) or qt.startswith(nt):
            score = 3
        elif qt in nt:
            score = 2
        else:
            score = 0
        if score and qa and (qa in na or na in qa):
            score += 2
        if score and r["title"].startswith("[세트]"):
            score -= 1
        if score > best_score:
            best, best_score = r, score
    if best_score < 2:
        return None, best_score
    return best, best_score


def _aladin_product(item_id, deadline):
    """상품 페이지에서 제목·저자·장르·쪽수·세로 길이."""
    import requests
    left = min(3.5, deadline - time.monotonic())
    if left <= 0.5:
        return {}
    r = requests.get(ALADIN + "/shop/wproduct.aspx", params={"ItemId": item_id},
                     timeout=left, headers={"User-Agent": UA})
    h = r.text
    title = re.search(r'<title id="Title">(.*?)</title>', h, re.S)
    title_txt = ""
    if title:
        title_txt = re.sub(r"<[^>]+>", "", title.group(1)).split("|")[0].strip()
    author = re.search(r'AuthorSearch=[^"]*"[^>]*>([^<]+)</a>', h)
    pages = re.search(r"<li>\s*([0-9]{2,4})\s*쪽", h)
    size = re.search(r"([0-9]{2,4})\s*\*\s*([0-9]{2,4})\s*mm", h)
    names = []
    cat = re.search(r'id="ulCategory"(.*?)</ul>', h, re.S)
    if cat:
        names = [re.sub(r"<[^>]+>", "", x).strip()
                 for x in re.findall(r"<a[^>]*wbrowse[^>]*>(.*?)</a>", cat.group(1), re.S)]
        names = [n for n in names if n and n not in ("국내도서", "외국도서", "접기", "펼치기", "더보기")]
    return {
        "title": title_txt,
        "author": re.sub(r"<[^>]+>", "", author.group(1)).strip() if author else "",
        "genre": _map_genre(names),
        "pages": int(pages.group(1)) if pages else None,
        "height_mm": int(size.group(2)) if size else None,
    }


# ---- 알라딘 후보 캐시 (검색에서 받은 표지/책등 주소를 등록 때 재사용)

def _cache_read():
    try:
        with open(CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _cache_put(entry):
    try:
        data = _cache_read()
        data[str(entry["item_id"])] = entry
        if len(data) > 300:
            for k in list(data)[:-300]:
                data.pop(k, None)
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass


def _candidate(item, deadline, want_details=True):
    """검색 결과 한 건 → 화면에 띄울 카드 정보(표지는 로컬로 내려준다)."""
    d = {"item_id": item["item_id"], "title": item["title"],
         "author": item["author"], "genre": "", "pages": None,
         "height_mm": None, "cover": None, "spine_url": item.get("spine_url"),
         "cover_url": item.get("cover_url")}
    if want_details:
        try:
            d.update({k: v for k, v in _aladin_product(item["item_id"], deadline).items() if v})
        except Exception:
            pass
    if item.get("cover_url"):
        saved = _save_img(item["cover_url"], "a%s_cover.jpg" % item["item_id"], deadline)
        if saved:
            d["cover"] = saved[0]
    _cache_put(d)
    return d


def aladin_candidates(q, limit=5):
    """'이 책이 맞나요?' 목록: 표지·정식 제목·저자·장르·쪽수·높이."""
    from concurrent.futures import ThreadPoolExecutor
    deadline = time.monotonic() + 8.0
    rows = _aladin_search(q, "", deadline)
    if not rows:
        return []
    qt = _norm(q)
    def score(r):
        nt = _norm(r["title"])
        if not nt:
            return 0
        if nt == qt:
            return 5
        if nt.startswith(qt) or qt.startswith(nt):
            return 3
        if qt in nt:
            return 2
        return 1 if _norm(r["title"]).replace(" ", "").find(qt[:6]) >= 0 else 0
    rows = [r for r in rows if score(r) > 0]
    rows.sort(key=lambda r: (score(r), 0 if not r["title"].startswith("[세트]") else -1),
              reverse=True)
    rows = rows[:limit]
    if not rows:
        return []
    with ThreadPoolExecutor(max_workers=min(8, len(rows) * 2)) as ex:
        items = list(ex.map(lambda r: _candidate(r, deadline), rows))
    # 상세(쪽수·크기)를 못 받아온 항목은 한 번 더 시도한다
    for i, it in enumerate(items):
        if it.get("pages") or time.monotonic() > deadline - 1.5:
            continue
        try:
            more = _aladin_product(it["item_id"], deadline)
            for k, v in more.items():
                if v and not it.get(k):
                    it[k] = v
            _cache_put(it)
        except Exception:
            pass
    return items


def aladin_item(item_id):
    """itemId 하나로 등록용 정보를 만든다(캐시 우선)."""
    if not re.match(r"^\d{3,12}$", str(item_id or "")):
        return {}
    deadline = time.monotonic() + 8.0
    cached = _cache_read().get(str(item_id)) or {}
    info = {"matched": False}
    data = dict(cached)
    if not data.get("title"):
        try:
            data.update({k: v for k, v in _aladin_product(item_id, deadline).items() if v})
        except Exception:
            return info
    if not data.get("title"):
        return info
    info.update({
        "matched": True,
        "title": data.get("title") or "",
        "author": data.get("author") or "",
        "genre": data.get("genre") or "",
        "pages": data.get("pages"),
        "height_mm": data.get("height_mm"),
    })
    cover = data.get("cover")
    if not _img_exists(cover) and data.get("cover_url"):
        saved = _save_img(data["cover_url"], "a%s_cover.jpg" % item_id, deadline)
        cover = saved[0] if saved else None
    if cover and _img_exists(cover):
        info["cover"] = cover
    spine = data.get("spine")
    if not _img_exists(spine) and data.get("spine_url"):
        saved = _save_img(data["spine_url"], "a%s_spine.jpg" % item_id, deadline)
        if saved:
            spine = saved[0]
            ratio = _img_ratio(saved[1])
            if ratio:
                info["sw"] = max(0.04, min(0.2, round(ratio, 4)))
    if spine and _img_exists(spine):
        info["spine"] = spine
    data.update(info)
    _cache_put(data)
    return info


def aladin_lookup(title, author):
    """제목(+저자)만으로 찾기: 검색 → 상품 정보 → 표지·책등 저장."""
    deadline = time.monotonic() + 8.0
    info = {"matched": False}
    try:
        rows = _aladin_search(title, author, deadline)
        pick, score = _aladin_pick(rows, title, author)
        if not pick:
            return info
        cand = _candidate(pick, deadline, want_details=True)
        info.update({
            "matched": True,
            "exact": score >= 3,
            "title": cand.get("title") or pick["title"],
            "author": cand.get("author") or pick["author"],
            "genre": cand.get("genre") or "",
            "pages": cand.get("pages"),
            "height_mm": cand.get("height_mm"),
            "cover": cand.get("cover"),
        })
        spine = _save_img(cand.get("spine_url"), "a%s_spine.jpg" % pick["item_id"], deadline)
        if spine:
            info["spine"] = spine[0]
            ratio = _img_ratio(spine[1])
            if ratio:
                info["sw"] = max(0.04, min(0.2, round(ratio, 4)))
    except Exception:
        return info
    return info


APP_DIR = os.path.dirname(os.path.abspath(__file__))


@app.get("/")
@app.get("/index.html")
def page():
    """로컬에서 app.py 만 띄워도 화면을 확인할 수 있게 (앱에서는 호스트가 페이지를 직접 서빙한다)"""
    return send_from_directory(APP_DIR, "index.html", max_age=0)


@app.get("/assets/<path:name>")
def asset(name):
    try:
        return send_from_directory(os.path.join(APP_DIR, "assets"), name,
                                   max_age=604800)
    except Exception:
        return ("not found", 404)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8765, debug=False)
