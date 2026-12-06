window.STIMULI = {
  "lead_s": 0.6,
  "duration_s": 1.6,
  "speech_onset_in_clip_s": 0.6,
  "width": 960,
  "height": 320,
  "sources": {
    "ba": "Ba.mov",
    "ga": "Ga.mov",
    "la": "La.mov",
    "pa": "Qi.mov",
    "ni": "Ni.mov",
    "nu": "Nu.mov",
    "qi": "IMG_6346.mov",
    "qu": "Qu.mov"
  },
  "raw_onsets_s": {
    "ba": 1.075,
    "ga": 0.93,
    "la": 1.335,
    "pa": 1.4,
    "ni": 0.525,
    "nu": 1.06,
    "qi": 1.12,
    "qu": 0.79
  },
  "pairs": [
    {
      "pair": "ba_ga",
      "language": "English",
      "syllable1": "ba",
      "syllable2": "ga"
    },
    {
      "pair": "la_pa",
      "language": "English",
      "syllable1": "la",
      "syllable2": "pa"
    },
    {
      "pair": "ni_nu",
      "language": "Chinese",
      "syllable1": "ni",
      "syllable2": "nu"
    },
    {
      "pair": "qi_qu",
      "language": "Chinese",
      "syllable1": "qi",
      "syllable2": "qu"
    }
  ],
  "stimuli": [
    {
      "file": "ba_ga__A-ba__V-ba.mp4",
      "pair": "ba_ga",
      "language": "English",
      "syllable1": "ba",
      "syllable2": "ga",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "ba",
      "video": "ba"
    },
    {
      "file": "ba_ga__A-ga__V-ga.mp4",
      "pair": "ba_ga",
      "language": "English",
      "syllable1": "ba",
      "syllable2": "ga",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "ga",
      "video": "ga"
    },
    {
      "file": "ba_ga__A-ba__V-ga.mp4",
      "pair": "ba_ga",
      "language": "English",
      "syllable1": "ba",
      "syllable2": "ga",
      "condition": "AV_mismatch",
      "subtype": "mcgurk_A1V2",
      "audio": "ba",
      "video": "ga"
    },
    {
      "file": "ba_ga__A-ga__V-ba.mp4",
      "pair": "ba_ga",
      "language": "English",
      "syllable1": "ba",
      "syllable2": "ga",
      "condition": "AV_mismatch",
      "subtype": "reverse_A2V1",
      "audio": "ga",
      "video": "ba"
    },
    {
      "file": "la_pa__A-la__V-la.mp4",
      "pair": "la_pa",
      "language": "English",
      "syllable1": "la",
      "syllable2": "pa",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "la",
      "video": "la"
    },
    {
      "file": "la_pa__A-pa__V-pa.mp4",
      "pair": "la_pa",
      "language": "English",
      "syllable1": "la",
      "syllable2": "pa",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "pa",
      "video": "pa"
    },
    {
      "file": "la_pa__A-la__V-pa.mp4",
      "pair": "la_pa",
      "language": "English",
      "syllable1": "la",
      "syllable2": "pa",
      "condition": "AV_mismatch",
      "subtype": "mcgurk_A1V2",
      "audio": "la",
      "video": "pa"
    },
    {
      "file": "la_pa__A-pa__V-la.mp4",
      "pair": "la_pa",
      "language": "English",
      "syllable1": "la",
      "syllable2": "pa",
      "condition": "AV_mismatch",
      "subtype": "reverse_A2V1",
      "audio": "pa",
      "video": "la"
    },
    {
      "file": "ni_nu__A-ni__V-ni.mp4",
      "pair": "ni_nu",
      "language": "Chinese",
      "syllable1": "ni",
      "syllable2": "nu",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "ni",
      "video": "ni"
    },
    {
      "file": "ni_nu__A-nu__V-nu.mp4",
      "pair": "ni_nu",
      "language": "Chinese",
      "syllable1": "ni",
      "syllable2": "nu",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "nu",
      "video": "nu"
    },
    {
      "file": "ni_nu__A-ni__V-nu.mp4",
      "pair": "ni_nu",
      "language": "Chinese",
      "syllable1": "ni",
      "syllable2": "nu",
      "condition": "AV_mismatch",
      "subtype": "mcgurk_A1V2",
      "audio": "ni",
      "video": "nu"
    },
    {
      "file": "ni_nu__A-nu__V-ni.mp4",
      "pair": "ni_nu",
      "language": "Chinese",
      "syllable1": "ni",
      "syllable2": "nu",
      "condition": "AV_mismatch",
      "subtype": "reverse_A2V1",
      "audio": "nu",
      "video": "ni"
    },
    {
      "file": "qi_qu__A-qi__V-qi.mp4",
      "pair": "qi_qu",
      "language": "Chinese",
      "syllable1": "qi",
      "syllable2": "qu",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "qi",
      "video": "qi"
    },
    {
      "file": "qi_qu__A-qu__V-qu.mp4",
      "pair": "qi_qu",
      "language": "Chinese",
      "syllable1": "qi",
      "syllable2": "qu",
      "condition": "AV_match",
      "subtype": "match",
      "audio": "qu",
      "video": "qu"
    },
    {
      "file": "qi_qu__A-qi__V-qu.mp4",
      "pair": "qi_qu",
      "language": "Chinese",
      "syllable1": "qi",
      "syllable2": "qu",
      "condition": "AV_mismatch",
      "subtype": "mcgurk_A1V2",
      "audio": "qi",
      "video": "qu"
    },
    {
      "file": "qi_qu__A-qu__V-qi.mp4",
      "pair": "qi_qu",
      "language": "Chinese",
      "syllable1": "qi",
      "syllable2": "qu",
      "condition": "AV_mismatch",
      "subtype": "reverse_A2V1",
      "audio": "qu",
      "video": "qi"
    }
  ]
};
