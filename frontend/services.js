import {lang} from './locale.js'
import {english} from './services-en.js'
const korean = [
  {id:'supplier',title:'한국 공급업체',goal:'해외 바이어 찾기',
   intro:'한국 제품을 판매할 해외 수입사와 유통사를 찾습니다.',
   fields:['수출 품목','진출 희망 국가','희망 유통 채널'],
   example:'예시 · 스킨케어 제품 / 일본 / 현지 드럭스토어 납품 경험'},
  {id:'buyer',title:'한국 바이어',goal:'해외 공급처 찾기',
   intro:'한국으로 수입할 제품을 생산하거나 공급하는 해외 업체를 비교합니다.',
   fields:['수입 품목','공급 희망 국가','발주 조건'],
   example:'예시 · 식품 포장재 / 베트남 / 1천 개 단위 주문 가능'},
  {id:'manufacturer',title:'해외 제조업체',goal:'한국 유통 파트너 찾기',
   intro:'한국 시장 진출을 위해 제품군에 맞는 국내 수입사와 브랜드를 찾습니다.',
   fields:['생산 품목','제조 국가','희망 협업 조건'],
   example:'예시 · 주방용품 / 태국 / 자체 브랜드 위탁 생산 가능'},
  {id:'importer',title:'해외 바이어',goal:'한국 제조사 찾기',
   intro:'해외 판매용 한국 제품을 공급할 제조사와 수출사를 비교합니다.',
   fields:['구매 품목','판매 국가','필수 공급 조건'],
   example:'예시 · 음료 / 미국 / 영문 라벨 제작과 수출 경험'},
  {id:'forwarder',title:'한국 포워더 소개',goal:'국제 운송 파트너 찾기',
   intro:'운송 구간과 화물 특성에 맞는 한국 포워더를 찾고 양측 동의 후 소개합니다. 운송 예약과 통관 대행은 포함되지 않습니다.',
   fields:['화물 종류','출발지 → 도착지','물량과 운송 방식'],
   example:'예시 · 자동차 부품 / 부산 → 함부르크 / 20피트 컨테이너 1대, 해상 운송'}
]
export function localizedServices(){
  return lang==='en'?korean.map(({id})=>({id,...english[id]})):korean
}
