import type { CauseType, ErrorCode, Lang, Severity } from './api/types';

const en = {
  tagline: 'Check a leaf. Get reviewed advice.',
  sections: 'Sections',
  tabCheck: 'Check leaf',
  tabHistory: 'History',
  tabAbout: 'About',
  sampleBanner:
    'Sample version: every result here is made up. No disease model or reviewed advice is connected yet. Do not treat a plant based on it.',
  disclaimer:
    'Advisory only. This tool does not replace your agriculture officer. Always read the product label before spraying.',

  uploadTitle: 'Check a leaf photo',
  cropLabel: '1. Which crop is it?',
  photoLabel: '2. Add a photo',
  pickCropFirst: 'Choose the crop first.',
  takePhoto: 'Take a photo',
  fromGallery: 'Choose from gallery',
  photoNote: 'JPG or PNG',
  uploadNote: 'In this sample version, any photo shows the same made-up result for the crop you picked.',
  tipsTitle: 'For a clear result',
  tips: ['One leaf, filling most of the frame', 'Daylight, no flash', 'Plain background if possible'],
  sampleTitle: 'No leaf with you? See a sample result',
  sampleNote: 'These show how each kind of result looks.',
  loadingCrops: 'Loading crops…',

  analyzing: 'Checking your leaf…',
  steps: ['Checking the photo', 'Identifying the problem', 'Measuring severity', 'Finding reviewed advice'],
  cancel: 'Cancel',

  sampleResult: 'Sample result',
  sampleResultOwnPhoto: 'Sample result. It does not come from your photo.',
  confidence: 'Confidence',
  severity: 'Estimated severity',
  severityMissing: 'Severity could not be measured from this photo.',
  ofLeaf: 'of leaf area',
  sevNote: 'These bands are placeholders until an agriculture expert confirms the scale for this crop.',
  others: 'What the model considered',
  photo: 'Photo',
  heatmap: 'Heatmap',
  imageView: 'Picture view',
  heatNote: 'Warmer colours show where the model looked.',
  heatNoteSample: 'A made-up heatmap, to show how it will look.',
  yourPhoto: 'Your leaf photo',
  sampleImg: 'Sample drawing',
  photoNotKept: 'Photos are not kept in your history.',
  another: 'Check another leaf',
  retake: 'Take another photo',
  backToHistory: 'Back to history',

  advice: 'Treatment advice',
  adviceType: 'Type of advice',
  organic: 'Organic',
  chemical: 'Chemical',
  safety: 'Safety',
  dose: 'Dose',
  interval: 'Interval',
  pending: 'Not available yet. It will be copied from the official source and shown after an expert has reviewed it.',
  pendingMore: 'Other options and doses will be copied from the official source and shown after an expert has reviewed them.',
  noneListed: 'The reviewed source lists nothing here. Ask your Krishi Bhavan officer.',
  adviceMissing: 'There is no advice for this problem yet. Ask your Krishi Bhavan officer.',
  source: 'Source',
  editionPending: 'edition to be confirmed',
  reviewed: 'Reviewed by',
  reviewPending: 'Not reviewed yet',
  listen: 'Listen',
  stop: 'Stop',
  noVoice: 'This phone has no English voice installed, so the advice can’t be read aloud.',

  unsureTitle: 'Not sure about this photo',
  unsureBody: 'The result is too uncertain, so no disease or treatment is shown. Try another photo:',
  notLeafTitle: 'This doesn’t look like a leaf',
  notLeafBody: 'No result is shown, because the photo doesn’t seem to show a leaf. Try another photo:',
  healthyTitle: 'Healthy leaf',
  healthyBody: 'No sign of disease was found, so no spray is needed. Keep checking the plant every week.',

  helpTitle: 'Ask an expert',
  helpBody: 'Show the leaf at your Krishi Bhavan, or call the free Kisan Call Centre. It is open every day, 6 am to 10 pm.',
  call: 'Call',

  errorTitle: 'The photo could not be checked',
  tryAgain: 'Try again',
  back: 'Go back',

  histTitle: 'Past checks',
  histEmpty: 'No checks yet. Results you get will be listed here.',
  histNote: 'Kept only on this device.',
  clear: 'Clear history',
  clearSure: 'Delete all past checks?',
  clearYes: 'Delete',
  sample: 'Sample',
  badgeUnsure: 'Not sure',
  badgeNotLeaf: 'Not a leaf',
  badgeHealthy: 'Healthy',
  confidenceWord: 'confidence',

  aboutTitle: 'About this app',
  aboutIntro:
    'This app looks at a photo of a leaf, names the likely disease or pest, estimates how much of the leaf is affected, and shows treatment advice. It is a student final year project.',
  aboutLimitsTitle: 'What to keep in mind',
  aboutLimits: [
    'It can be wrong. Many diseases, pests and nutrient problems look alike on a leaf.',
    'It knows only the crops you can pick on the first screen, and only some of their diseases.',
    'When it is not sure, it says so and shows no treatment.',
    'Severity is an estimate from the photo, not a field inspection.',
    'It needs an internet connection to check a photo.',
  ],
  aboutAdviceTitle: 'Where the advice comes from',
  aboutAdvice:
    'Chemicals and doses may come only from official sources, such as the KAU Package of Practices. They are shown only after a named expert has reviewed them. The app never makes up a dose.',
  aboutPrivacyTitle: 'Your photos',
  aboutPrivacy:
    'The location is removed from your photo on your phone before it is sent. Your list of past checks stays on this device and doesn’t include the photos.',
  aboutPrivacySample: 'In this sample version, photos never leave your device.',
};

export type Strings = typeof en;

const ml: Strings = {
  tagline: 'ഇല പരിശോധിക്കൂ. അംഗീകൃത ഉപദേശം നേടൂ.',
  sections: 'വിഭാഗങ്ങൾ',
  tabCheck: 'ഇല പരിശോധന',
  tabHistory: 'ചരിത്രം',
  tabAbout: 'വിവരങ്ങൾ',
  sampleBanner:
    'സാമ്പിൾ പതിപ്പ്: ഇവിടെയുള്ള ഫലങ്ങളെല്ലാം സാങ്കൽപ്പികമാണ്. രോഗനിർണയ മോഡലും അംഗീകൃത ഉപദേശവും ഇതുവരെ ബന്ധിപ്പിച്ചിട്ടില്ല. ഇത് നോക്കി ചെടിയെ ചികിത്സിക്കരുത്.',
  disclaimer:
    'ഉപദേശം മാത്രം. ഇത് കൃഷി ഉദ്യോഗസ്ഥന് പകരമല്ല. സ്പ്രേ ചെയ്യുന്നതിന് മുമ്പ് ഉൽപ്പന്ന ലേബൽ വായിക്കുക.',

  uploadTitle: 'ഇലയുടെ ഫോട്ടോ പരിശോധിക്കുക',
  cropLabel: '1. ഏത് വിളയാണ്?',
  photoLabel: '2. ഫോട്ടോ ചേർക്കുക',
  pickCropFirst: 'ആദ്യം വിള തിരഞ്ഞെടുക്കുക.',
  takePhoto: 'ഫോട്ടോ എടുക്കുക',
  fromGallery: 'ഗാലറിയിൽ നിന്ന് തിരഞ്ഞെടുക്കുക',
  photoNote: 'JPG അല്ലെങ്കിൽ PNG',
  uploadNote: 'ഈ സാമ്പിൾ പതിപ്പിൽ, ഏത് ഫോട്ടോയ്ക്കും തിരഞ്ഞെടുത്ത വിളയുടെ ഒരേ സാങ്കൽപ്പിക ഫലം കാണിക്കും.',
  tipsTitle: 'വ്യക്തമായ ഫലത്തിന്',
  tips: ['ഒരു ഇല, ഫ്രെയിമിൽ നിറഞ്ഞ്', 'പകൽ വെളിച്ചം, ഫ്ലാഷ് വേണ്ട', 'സാധ്യമെങ്കിൽ ലളിതമായ പശ്ചാത്തലം'],
  sampleTitle: 'ഇല കൈയിലില്ലേ? സാമ്പിൾ ഫലം കാണുക',
  sampleNote: 'ഓരോ തരം ഫലവും എങ്ങനെ കാണപ്പെടുമെന്ന് ഇവ കാണിക്കുന്നു.',
  loadingCrops: 'വിളകൾ ലോഡ് ചെയ്യുന്നു…',

  analyzing: 'ഇല പരിശോധിക്കുന്നു',
  steps: ['ഫോട്ടോ പരിശോധിക്കുന്നു', 'പ്രശ്നം തിരിച്ചറിയുന്നു', 'തീവ്രത അളക്കുന്നു', 'അംഗീകൃത ഉപദേശം കണ്ടെത്തുന്നു'],
  cancel: 'റദ്ദാക്കുക',

  sampleResult: 'സാമ്പിൾ ഫലം',
  sampleResultOwnPhoto: 'സാമ്പിൾ ഫലം. ഇത് നിങ്ങളുടെ ഫോട്ടോയിൽ നിന്നുള്ളതല്ല.',
  confidence: 'ഉറപ്പ്',
  severity: 'കണക്കാക്കിയ തീവ്രത',
  severityMissing: 'ഈ ഫോട്ടോയിൽ നിന്ന് തീവ്രത അളക്കാൻ കഴിഞ്ഞില്ല.',
  ofLeaf: 'ഇല ബാധിച്ചു',
  sevNote: 'ഈ വിളയ്ക്കുള്ള സ്കെയിൽ കൃഷി വിദഗ്ധൻ സ്ഥിരീകരിക്കുന്നതുവരെ ഈ പരിധികൾ താൽക്കാലികമാണ്.',
  others: 'മോഡൽ പരിഗണിച്ചവ',
  photo: 'ഫോട്ടോ',
  heatmap: 'ഹീറ്റ്മാപ്പ്',
  imageView: 'ചിത്രം കാണുന്ന രീതി',
  heatNote: 'ചൂടുള്ള നിറങ്ങൾ മോഡൽ ശ്രദ്ധിച്ച ഭാഗങ്ങൾ കാണിക്കുന്നു.',
  heatNoteSample: 'എങ്ങനെ കാണപ്പെടുമെന്ന് കാണിക്കാനുള്ള സാങ്കൽപ്പിക ഹീറ്റ്മാപ്പ്.',
  yourPhoto: 'നിങ്ങളുടെ ഇലയുടെ ഫോട്ടോ',
  sampleImg: 'സാമ്പിൾ ചിത്രം',
  photoNotKept: 'ചരിത്രത്തിൽ ഫോട്ടോകൾ സൂക്ഷിക്കുന്നില്ല.',
  another: 'മറ്റൊരു ഇല പരിശോധിക്കുക',
  retake: 'മറ്റൊരു ഫോട്ടോ എടുക്കുക',
  backToHistory: 'ചരിത്രത്തിലേക്ക് മടങ്ങുക',

  advice: 'ചികിത്സാ ഉപദേശം',
  adviceType: 'ഉപദേശത്തിന്റെ തരം',
  organic: 'ജൈവം',
  chemical: 'രാസം',
  safety: 'സുരക്ഷ',
  dose: 'അളവ്',
  interval: 'ഇടവേള',
  pending: 'ഇപ്പോൾ ലഭ്യമല്ല. ഔദ്യോഗിക ഉറവിടത്തിൽ നിന്ന് പകർത്തി, വിദഗ്ധൻ പരിശോധിച്ച ശേഷം ഇവിടെ കാണിക്കും.',
  pendingMore: 'മറ്റ് മാർഗങ്ങളും അളവുകളും ഔദ്യോഗിക ഉറവിടത്തിൽ നിന്ന് പകർത്തി, വിദഗ്ധൻ പരിശോധിച്ച ശേഷം ഇവിടെ കാണിക്കും.',
  noneListed: 'പരിശോധിച്ച ഉറവിടത്തിൽ ഇവിടെ ഒന്നും നൽകിയിട്ടില്ല. കൃഷിഭവനിലെ ഉദ്യോഗസ്ഥനോട് ചോദിക്കുക.',
  adviceMissing: 'ഈ പ്രശ്നത്തിന് ഇതുവരെ ഉപദേശം ലഭ്യമല്ല. കൃഷിഭവനിലെ ഉദ്യോഗസ്ഥനോട് ചോദിക്കുക.',
  source: 'ഉറവിടം',
  editionPending: 'പതിപ്പ് സ്ഥിരീകരിക്കണം',
  reviewed: 'പരിശോധിച്ചത്',
  reviewPending: 'ഇതുവരെ പരിശോധിച്ചിട്ടില്ല',
  listen: 'കേൾക്കുക',
  stop: 'നിർത്തുക',
  noVoice: 'ഈ ഫോണിൽ മലയാളം ശബ്ദം ഇല്ലാത്തതിനാൽ ഉപദേശം വായിച്ചു കേൾപ്പിക്കാൻ കഴിയില്ല.',

  unsureTitle: 'ഈ ഫോട്ടോയിൽ ഉറപ്പില്ല',
  unsureBody: 'ഫലം വേണ്ടത്ര ഉറപ്പുള്ളതല്ല, അതിനാൽ രോഗമോ ചികിത്സയോ കാണിക്കുന്നില്ല. മറ്റൊരു ഫോട്ടോ എടുത്തുനോക്കൂ:',
  notLeafTitle: 'ഇത് ഇലയാണെന്ന് തോന്നുന്നില്ല',
  notLeafBody: 'ഫോട്ടോയിൽ ഇല കാണാത്തതിനാൽ ഫലം കാണിക്കുന്നില്ല. മറ്റൊരു ഫോട്ടോ എടുത്തുനോക്കൂ:',
  healthyTitle: 'ആരോഗ്യമുള്ള ഇല',
  healthyBody: 'രോഗലക്ഷണങ്ങൾ കണ്ടില്ല, അതിനാൽ സ്പ്രേ ആവശ്യമില്ല. ആഴ്ചതോറും ചെടി പരിശോധിക്കുക.',

  helpTitle: 'വിദഗ്ധനോട് ചോദിക്കുക',
  helpBody:
    'ഇല കൃഷിഭവനിൽ കാണിക്കുക, അല്ലെങ്കിൽ സൗജന്യ കിസാൻ കോൾ സെന്ററിലേക്ക് വിളിക്കുക. എല്ലാ ദിവസവും രാവിലെ 6 മുതൽ രാത്രി 10 വരെ.',
  call: 'വിളിക്കുക',

  errorTitle: 'ഫോട്ടോ പരിശോധിക്കാൻ കഴിഞ്ഞില്ല',
  tryAgain: 'വീണ്ടും ശ്രമിക്കുക',
  back: 'മടങ്ങുക',

  histTitle: 'മുൻ പരിശോധനകൾ',
  histEmpty: 'ഇതുവരെ പരിശോധനകളില്ല. ലഭിക്കുന്ന ഫലങ്ങൾ ഇവിടെ കാണാം.',
  histNote: 'ഈ ഉപകരണത്തിൽ മാത്രം സൂക്ഷിക്കുന്നു.',
  clear: 'ചരിത്രം മായ്ക്കുക',
  clearSure: 'എല്ലാ മുൻ പരിശോധനകളും മായ്ക്കണോ?',
  clearYes: 'മായ്ക്കുക',
  sample: 'സാമ്പിൾ',
  badgeUnsure: 'ഉറപ്പില്ല',
  badgeNotLeaf: 'ഇലയല്ല',
  badgeHealthy: 'ആരോഗ്യം',
  confidenceWord: 'ഉറപ്പ്',

  aboutTitle: 'ഈ ആപ്പിനെക്കുറിച്ച്',
  aboutIntro:
    'ഈ ആപ്പ് ഇലയുടെ ഫോട്ടോ നോക്കി സാധ്യതയുള്ള രോഗമോ കീടമോ പറയുന്നു, ഇലയുടെ എത്ര ഭാഗം ബാധിച്ചെന്ന് കണക്കാക്കുന്നു, ചികിത്സാ ഉപദേശം കാണിക്കുന്നു. ഇത് വിദ്യാർത്ഥികളുടെ അവസാന വർഷ പ്രോജക്റ്റാണ്.',
  aboutLimitsTitle: 'ഓർമ്മിക്കേണ്ട കാര്യങ്ങൾ',
  aboutLimits: [
    'ഇതിന് തെറ്റ് പറ്റാം. പല രോഗങ്ങളും കീടബാധയും പോഷകക്കുറവും ഇലയിൽ ഒരുപോലെ തോന്നാം.',
    'ആദ്യ സ്ക്രീനിൽ കാണുന്ന വിളകളും അവയുടെ ചില രോഗങ്ങളും മാത്രമേ ഇതിന് അറിയൂ.',
    'ഉറപ്പില്ലെങ്കിൽ അത് പറയും, ചികിത്സ കാണിക്കില്ല.',
    'തീവ്രത ഫോട്ടോയിൽ നിന്നുള്ള ഏകദേശ കണക്കാണ്, തോട്ടത്തിലെ പരിശോധനയല്ല.',
    'ഫോട്ടോ പരിശോധിക്കാൻ ഇന്റർനെറ്റ് വേണം.',
  ],
  aboutAdviceTitle: 'ഉപദേശം എവിടെ നിന്ന്',
  aboutAdvice:
    'KAU പാക്കേജ് ഓഫ് പ്രാക്ടീസസ് പോലുള്ള ഔദ്യോഗിക ഉറവിടങ്ങളിൽ നിന്നുള്ള രാസവസ്തുക്കളും അളവുകളും മാത്രമേ ഉപയോഗിക്കൂ. പേരുള്ള ഒരു വിദഗ്ധൻ പരിശോധിച്ച ശേഷമേ അവ കാണിക്കൂ. ആപ്പ് സ്വയം അളവ് ഉണ്ടാക്കില്ല.',
  aboutPrivacyTitle: 'നിങ്ങളുടെ ഫോട്ടോകൾ',
  aboutPrivacy:
    'അയയ്ക്കുന്നതിന് മുമ്പ് ഫോട്ടോയിലെ ലൊക്കേഷൻ നിങ്ങളുടെ ഫോണിൽ വെച്ചുതന്നെ നീക്കം ചെയ്യും. മുൻ പരിശോധനകളുടെ പട്ടിക ഈ ഉപകരണത്തിൽ മാത്രം സൂക്ഷിക്കുന്നു, അതിൽ ഫോട്ടോകളില്ല.',
  aboutPrivacySample: 'ഈ സാമ്പിൾ പതിപ്പിൽ ഫോട്ടോകൾ നിങ്ങളുടെ ഉപകരണത്തിന് പുറത്തേക്ക് പോകുന്നില്ല.',
};

export const strings: Record<Lang, Strings> = { en, ml };

export const causeNames: Record<Lang, Record<CauseType, string>> = {
  en: {
    fungal: 'Fungal disease',
    bacterial: 'Bacterial disease',
    viral: 'Viral disease',
    pest: 'Pest damage',
    nutrient: 'Nutrient problem',
    none: '',
  },
  ml: {
    fungal: 'ഫംഗസ് രോഗം',
    bacterial: 'ബാക്ടീരിയ രോഗം',
    viral: 'വൈറസ് രോഗം',
    pest: 'കീടബാധ',
    nutrient: 'പോഷക പ്രശ്നം',
    none: '',
  },
};

export const levelNames: Record<Lang, Record<Severity['level'], string>> = {
  en: { early: 'Early', moderate: 'Moderate', severe: 'Severe' },
  ml: { early: 'പ്രാരംഭം', moderate: 'മിതം', severe: 'രൂക്ഷം' },
};

export const errorTexts: Record<Lang, Record<ErrorCode, string>> = {
  en: {
    no_connection: 'The server could not be reached. Check your internet connection and try again.',
    invalid_image: 'This file could not be opened as a photo. Choose another one.',
    unsupported_type: 'Only JPG and PNG photos work. Choose another one.',
    file_too_large: 'This photo is too large. Choose one under 8 MB.',
    unknown_crop: 'This crop can’t be checked at the moment. Go back and choose another crop.',
    server_error: 'Something went wrong on the server. Try again in a few minutes.',
  },
  ml: {
    no_connection: 'സെർവറുമായി ബന്ധപ്പെടാൻ കഴിഞ്ഞില്ല. ഇന്റർനെറ്റ് കണക്ഷൻ പരിശോധിച്ച് വീണ്ടും ശ്രമിക്കുക.',
    invalid_image: 'ഈ ഫയൽ ഫോട്ടോയായി തുറക്കാൻ കഴിഞ്ഞില്ല. മറ്റൊന്ന് തിരഞ്ഞെടുക്കുക.',
    unsupported_type: 'JPG, PNG ഫോട്ടോകൾ മാത്രമേ ഉപയോഗിക്കാനാകൂ. മറ്റൊന്ന് തിരഞ്ഞെടുക്കുക.',
    file_too_large: 'ഈ ഫോട്ടോ വളരെ വലുതാണ്. 8 MB-യിൽ താഴെയുള്ള ഒന്ന് തിരഞ്ഞെടുക്കുക.',
    unknown_crop: 'ഈ വിള ഇപ്പോൾ പരിശോധിക്കാൻ കഴിയില്ല. മടങ്ങിപ്പോയി മറ്റൊരു വിള തിരഞ്ഞെടുക്കുക.',
    server_error: 'സെർവറിൽ എന്തോ പിശക് സംഭവിച്ചു. കുറച്ച് മിനിറ്റിന് ശേഷം വീണ്ടും ശ്രമിക്കുക.',
  },
};
