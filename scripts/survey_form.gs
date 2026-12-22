/**
 * Membuat Google Form survei realisme komposit (Tugas CPMK 4, penilaian subjektif >= 5 responden).
 *
 * Cara pakai:
 *  1. Jalankan `python run_all.py` -> outputs/survey/form/Gambar_1.jpg ... Gambar_N.jpg
 *  2. Di Google Drive buat folder bernama  survey_cpmk4  dan unggah SEMUA Gambar_*.jpg ke sana.
 *     (JANGAN unggah KUNCI_jangan_dibagikan.csv)
 *  3. Buka https://script.google.com -> New project -> tempel seluruh file ini -> Save.
 *  4. Pilih fungsi buatForm -> Run -> izinkan akses (Drive, Forms, Sheets).
 *  5. Lihat Execution log: link form untuk responden + link edit + link spreadsheet jawaban.
 *
 * Desain: satu bagian (section) per gambar. Tiap gambar berisi 4 hasil (A-D) dari metode
 * berbeda; urutan huruf sudah diacak per adegan oleh run_all.py (seed tetap), dan nama metode
 * tidak ditampilkan supaya responden tidak bias.
 */
var FOLDER_NAME = 'survey_cpmk4';
var FORM_TITLE = 'Survei Realisme Foto Komposit (Tugas Visi Komputer)';

function buatForm() {
  var folders = DriveApp.getFoldersByName(FOLDER_NAME);
  if (!folders.hasNext()) throw new Error('Folder "' + FOLDER_NAME + '" tidak ditemukan di Drive');
  var folder = folders.next();

  var form = FormApp.create(FORM_TITLE);
  form.setDescription(
    'Setiap halaman menampilkan 4 versi (A, B, C, D) dari satu foto komposit: sebuah objek ' +
    'dipotret di satu tempat lalu ditempel ke foto latar lain. Pilih SATU versi yang menurut Anda ' +
    'paling realistis (paling terlihat seperti benar-benar dipotret di tempat itu). ' +
    'Perhatikan tepi objek dan kecocokan warna/cahaya. Perbesar gambar bila perlu. ' +
    'Survei anonim, tidak mengumpulkan email, sekitar 3 menit.');
  form.setCollectEmail(false);
  form.setProgressBar(true);

  var n = 0;
  for (var i = 1; ; i++) {
    var files = folder.getFilesByName('Gambar_' + i + '.jpg');
    if (!files.hasNext()) break;
    if (i > 1) form.addPageBreakItem().setTitle('Gambar ' + i);
    form.addImageItem()
        .setTitle('Gambar ' + i)
        .setImage(files.next().getBlob())
        .setWidth(740);
    form.addMultipleChoiceItem()
        .setTitle('Gambar ' + i + ': versi mana yang paling realistis?')
        .setChoiceValues(['A', 'B', 'C', 'D'])
        .setRequired(true);
    n++;
  }
  if (n === 0) throw new Error('Tidak ada Gambar_1.jpg di folder ' + FOLDER_NAME);

  var ss = SpreadsheetApp.create(FORM_TITLE + ' (Jawaban)');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());

  Logger.log('Jumlah gambar     : ' + n);
  Logger.log('Link responden    : ' + form.getPublishedUrl());
  Logger.log('Link edit form    : ' + form.getEditUrl());
  Logger.log('Spreadsheet jawab : ' + ss.getUrl());
}
