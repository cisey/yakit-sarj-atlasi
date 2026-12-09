// Derince pilotu: operatör adı, koordinat ve Google işletme kimliği doğrulanan kayıtlar.
(() => {
  const profiller = new Map([
    ["Shell|40.76162|29.85138", "ChIJyScTFR5HyxQRqOvUtfdI1wE"],
    ["Petrol Ofisi|40.75710|29.83845", "ChIJ60tk3RlHyxQRaquKVKC6ZJM"],
    ["Zes|40.75760|29.85074", "ChIJj-4g8BJHyxQROyEU3qitcyY"],
  ]);

  globalThis.istasyonGoogleProfili = (marka, enlem, boylam) => {
    if (!Number.isFinite(enlem) || !Number.isFinite(boylam)) return "";
    const kimlik = profiller.get(`${marka}|${enlem.toFixed(5)}|${boylam.toFixed(5)}`);
    if (!kimlik) return "";

    const konum = encodeURIComponent(`${enlem},${boylam}`);
    const url = `https://www.google.com/maps/search/?api=1&amp;query=${konum}&amp;query_place_id=${encodeURIComponent(kimlik)}`;
    return `<a class="google-profil" href="${url}" target="_blank" rel="noopener noreferrer">Google puan ve yorumları ↗</a>`;
  };
})();
