
// 自由旅行 FREE TRIP
// 観光地写真管理システム

window.TRAVEL_PHOTOS = {};

// 商用利用可能なライセンスの候補
const allowedPhotoLicenses = [
 "CC0",
 "CC BY 2.0",
 "CC BY 2.5",
 "CC BY 3.0",
 "CC BY 4.0",
 "CC BY-SA 2.0",
 "CC BY-SA 2.5",
 "CC BY-SA 3.0",
 "CC BY-SA 4.0",
 "Public domain"
];

function cleanPhotoText(value){
 const doc = new DOMParser().parseFromString(
  String(value || ""),
  "text/html"
 );
 return doc.body.textContent.trim();
}

// Wikimedia Commonsの写真候補を検索
async function searchTravelPhotos(keyword){

 const params = new URLSearchParams({
  action:"query",
  generator:"search",
  gsrsearch:keyword+" filetype:bitmap",
  gsrnamespace:"6",
  gsrlimit:"12",
  prop:"imageinfo",
  iiprop:"url|extmetadata|mime",
  iiurlwidth:"640",
  format:"json",
  origin:"*"
 });

 const url =
  "https://commons.wikimedia.org/w/api.php?"
  +params.toString();

 try{

  const response = await fetch(url);

  if(!response.ok){
   throw new Error("写真検索に失敗しました");
  }

  const data = await response.json();

  const pages = Object.values(
   data.query?.pages || {}
  );

  return pages.map(page=>{

   const info = page.imageinfo?.[0];

   if(!info)return null;

   const meta = info.extmetadata || {};

   const license = cleanPhotoText(
    meta.LicenseShortName?.value
   );

   const author = cleanPhotoText(
    meta.Artist?.value
   );

   return {
    title:page.title,
    image:info.thumburl || info.url,
    originalImage:info.url,
    imageCredit:author,
    imageLicense:license,
    licenseUrl:meta.LicenseUrl?.value || "",
    imageSource:info.descriptionurl,
    description:cleanPhotoText(
     meta.ImageDescription?.value
    ),
    commercialCandidate:
     allowedPhotoLicenses.includes(license),
    verified:false
   };

  }).filter(photo=>
   photo &&
   photo.commercialCandidate &&
   photo.image &&
   photo.imageSource
  );

 }catch(error){

  console.warn(
   "写真候補を取得できませんでした",
   error
  );

  return [];
 }
}

// 確認済みの写真を観光地データに反映
function applyTravelPhotos(){

 if(!Array.isArray(window.TRAVEL_SPOTS)){
  return;
 }

 window.TRAVEL_SPOTS.forEach(spot=>{

  const photo = window.TRAVEL_PHOTOS[spot.id];

  if(!photo || photo.verified !== true){
   return;
  }

  if(!allowedPhotoLicenses.includes(
   photo.imageLicense
  )){
   return;
  }

  if(!photo.image || !photo.imageSource){
   return;
  }

  spot.image = photo.image;
  spot.imageCredit = photo.imageCredit;
  spot.imageLicense = photo.imageLicense;
  spot.imageSource = photo.imageSource;
  spot.imageLicenseUrl = photo.licenseUrl;
 });

}

// Wikimedia Commonsの検索ページ
function getCommonsSearchUrl(spot){

 return "https://commons.wikimedia.org/wiki/Special:MediaSearch?type=image&search="
  +encodeURIComponent(
   spot.name+" "+spot.prefecture
  );

}
