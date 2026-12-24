# 광남부동산 카드뉴스 도구

- 배경: 사장님 '건물사진' 폴더 [전면] 사진 50% + 위키미디어(퍼블릭도메인·CC0) 50%
- 이슈 주제와 비슷한 사진 사용: 아파트 시세·전세·청약 → apartment, 상가·빌딩·경매 → commercial(사장님 [전면] 사진 우선),
  오피스·업무지구 → office, 재건축·재개발·공급 → construction, 표지·정책·대출 → skyline
- fetch_photos.py OUT per_query max_total categories  /  prep_photo.py IN OUT  /  cards.py spec.json outdir

## 사진 재사용 금지 (사용자 요청 2026-12-24)
- 한 번 카드에 쓴 배경 사진은 다시 쓰지 않는다. photos/used.json에 날짜별로 기록하고, 새 카드 만들 때 여기 없는 사진만 고른다.
- 위키미디어는 클라우드에서 요청 시 429로 막히고, 퍼블릭도메인·CC0 서울 아파트 사진 자체가 거의 없음(2026-12-24 확인).
