window.KL4_LESSONS = {
  "version": 1,
  "rounds": [
    {
      "id": "kl4-v1-0-agglutinative-form",
      "model": "agglutinative",
      "task": "form",
      "examples": [
        {
          "english": "She walks",
          "kl4": "fonvuvnuci"
        },
        {
          "english": "They walk",
          "kl4": "fonvuvnoci"
        },
        {
          "english": "She walked",
          "kl4": "fonvuvnuwy"
        }
      ],
      "prompt": "They walked",
      "choices": [
        "fonvuvnowy",
        "fonvuvnewy",
        "fonvuvnope",
        "fonvuvnepe"
      ],
      "answer": 0
    },
    {
      "id": "kl4-v1-0-agglutinative-sentence",
      "model": "agglutinative",
      "task": "sentence",
      "examples": [
        {
          "english": "She likes cats.",
          "kl4": "ofi Niqyso cupwimcoba qenapy."
        },
        {
          "english": "She sees dogs.",
          "kl4": "ofi Niqyso toxifoba sirevy."
        },
        {
          "english": "He likes dogs.",
          "kl4": "ofi Budoqo cupwimcoba sirevy."
        },
        {
          "english": "He sees cats.",
          "kl4": "ofi Budoqo toxifoba qenapy."
        }
      ],
      "prompt": "ofi Niqyso cupwimcoba sirevy.",
      "choices": [
        "She sees cats.",
        "She likes dogs.",
        "He likes cats.",
        "He sees dogs."
      ],
      "answer": 1
    },
    {
      "id": "kl4-v1-0-fusional-form",
      "model": "fusional",
      "task": "form",
      "examples": [
        {
          "english": "She walks",
          "kl4": "qyrqirxoko"
        },
        {
          "english": "They walk",
          "kl4": "qyrqirxoje"
        },
        {
          "english": "They walked",
          "kl4": "qyrqirxojy"
        }
      ],
      "prompt": "She walked",
      "choices": [
        "qyrqirxode",
        "qyrqirxoty",
        "qyrqirxopa",
        "qyrqirxota"
      ],
      "answer": 2
    },
    {
      "id": "kl4-v1-0-fusional-sentence",
      "model": "fusional",
      "task": "sentence",
      "examples": [
        {
          "english": "She likes cats.",
          "kl4": "ope Tycolo cocaha vupwupcoto."
        },
        {
          "english": "She sees dogs.",
          "kl4": "ope Tycolo voqica kipyhoto."
        },
        {
          "english": "He likes dogs.",
          "kl4": "ope Qagaco voqica vupwupcoto."
        },
        {
          "english": "He sees cats.",
          "kl4": "ope Qagaco cocaha kipyhoto."
        }
      ],
      "prompt": "ope Tycolo cocaha kipyhoto.",
      "choices": [
        "He likes cats.",
        "He sees dogs.",
        "She likes dogs.",
        "She sees cats."
      ],
      "answer": 3
    },
    {
      "id": "kl4-v1-0-analytic-form",
      "model": "analytic",
      "task": "form",
      "examples": [
        {
          "english": "She walks",
          "kl4": "se fy tixyrecy"
        },
        {
          "english": "She walked",
          "kl4": "mu fy tixyrecy"
        },
        {
          "english": "They walked",
          "kl4": "mu so tixyrecy"
        }
      ],
      "prompt": "They walk",
      "choices": [
        "mo so tixyrecy",
        "se ta tixyrecy",
        "mo ta tixyrecy",
        "se so tixyrecy"
      ],
      "answer": 3
    },
    {
      "id": "kl4-v1-0-analytic-sentence",
      "model": "analytic",
      "task": "sentence",
      "examples": [
        {
          "english": "She likes cats.",
          "kl4": "owe Zopino zy cu vobytujo kecite."
        },
        {
          "english": "She sees dogs.",
          "kl4": "owe Zopino zy cu cyrijo jazece."
        },
        {
          "english": "He likes dogs.",
          "kl4": "owe Zuxevo zy cu vobytujo jazece."
        },
        {
          "english": "He sees cats.",
          "kl4": "owe Zuxevo zy cu cyrijo kecite."
        }
      ],
      "prompt": "owe Zuxevo zy cu vobytujo kecite.",
      "choices": [
        "He sees dogs.",
        "He likes cats.",
        "She sees cats.",
        "She likes dogs."
      ],
      "answer": 1
    },
    {
      "id": "kl4-v1-1-fusional-form",
      "model": "fusional",
      "task": "form",
      "examples": [
        {
          "english": "She helps",
          "kl4": "syfaredasi"
        },
        {
          "english": "They help",
          "kl4": "syfaredamy"
        },
        {
          "english": "They helped",
          "kl4": "syfaredase"
        }
      ],
      "prompt": "She helped",
      "choices": [
        "syfaredapa",
        "syfaredace",
        "syfaredavi",
        "syfaredafa"
      ],
      "answer": 0
    },
    {
      "id": "kl4-v1-1-fusional-sentence",
      "model": "fusional",
      "task": "sentence",
      "examples": [
        {
          "english": "They paint boats.",
          "kl4": "ufi canhemqi zolowynuce Qekfufqu."
        },
        {
          "english": "They make cars.",
          "kl4": "ufi tanusi vavebyguce Qekfufqu."
        },
        {
          "english": "We paint cars.",
          "kl4": "ufi tanusi zolowynuce Wydicu."
        },
        {
          "english": "We make boats.",
          "kl4": "ufi canhemqi vavebyguce Wydicu."
        }
      ],
      "prompt": "ufi canhemqi vavebyguce Qekfufqu.",
      "choices": [
        "They paint cars.",
        "They make boats.",
        "We paint boats.",
        "We make cars."
      ],
      "answer": 1
    },
    {
      "id": "kl4-v1-1-analytic-form",
      "model": "analytic",
      "task": "form",
      "examples": [
        {
          "english": "She helps",
          "kl4": "jomsurgo jy va"
        },
        {
          "english": "She helped",
          "kl4": "jomsurgo jy me"
        },
        {
          "english": "They helped",
          "kl4": "jomsurgo qi me"
        }
      ],
      "prompt": "They help",
      "choices": [
        "jomsurgo qi va",
        "jomsurgo ni va",
        "jomsurgo ni li",
        "jomsurgo qi li"
      ],
      "answer": 0
    },
    {
      "id": "kl4-v1-1-analytic-sentence",
      "model": "analytic",
      "task": "sentence",
      "examples": [
        {
          "english": "They paint boats.",
          "kl4": "igu Daravuni zowesype jydjifsi mu hi."
        },
        {
          "english": "They make cars.",
          "kl4": "igu Daravuni bunere hidumeri mu hi."
        },
        {
          "english": "We paint cars.",
          "kl4": "igu Tywati bunere jydjifsi mu hi."
        },
        {
          "english": "We make boats.",
          "kl4": "igu Tywati zowesype hidumeri mu hi."
        }
      ],
      "prompt": "igu Tywati zowesype jydjifsi mu hi.",
      "choices": [
        "They paint cars.",
        "We make cars.",
        "They make boats.",
        "We paint boats."
      ],
      "answer": 3
    },
    {
      "id": "kl4-v1-1-agglutinative-form",
      "model": "agglutinative",
      "task": "form",
      "examples": [
        {
          "english": "They help",
          "kl4": "cujotocebe"
        },
        {
          "english": "She helped",
          "kl4": "cujotocyto"
        },
        {
          "english": "They helped",
          "kl4": "cujotocybe"
        }
      ],
      "prompt": "She helps",
      "choices": [
        "cujotocewu",
        "cujotoceto",
        "cujotocowu",
        "cujotocoto"
      ],
      "answer": 1
    },
    {
      "id": "kl4-v1-1-agglutinative-sentence",
      "model": "agglutinative",
      "task": "sentence",
      "examples": [
        {
          "english": "They paint boats.",
          "kl4": "ywi myhyboma Vusytupy citunepyzy."
        },
        {
          "english": "They make cars.",
          "kl4": "ywi doheqa Vusytupy sunuqytyzy."
        },
        {
          "english": "We paint cars.",
          "kl4": "ywi doheqa Husiwy citunepyzy."
        },
        {
          "english": "We make boats.",
          "kl4": "ywi myhyboma Husiwy sunuqytyzy."
        }
      ],
      "prompt": "ywi doheqa Husiwy sunuqytyzy.",
      "choices": [
        "We paint boats.",
        "They paint cars.",
        "They make boats.",
        "We make cars."
      ],
      "answer": 3
    },
    {
      "id": "kl4-v1-2-analytic-form",
      "model": "analytic",
      "task": "form",
      "examples": [
        {
          "english": "She plays",
          "kl4": "joqynyni wu zi"
        },
        {
          "english": "She played",
          "kl4": "joqynyni so zi"
        },
        {
          "english": "They played",
          "kl4": "joqynyni so su"
        }
      ],
      "prompt": "They play",
      "choices": [
        "joqynyni cu se",
        "joqynyni cu su",
        "joqynyni wu su",
        "joqynyni wu se"
      ],
      "answer": 2
    },
    {
      "id": "kl4-v1-2-analytic-sentence",
      "model": "analytic",
      "task": "sentence",
      "examples": [
        {
          "english": "Alice reads books.",
          "kl4": "owo Tawoqiqa gimoxydo va xy dadygaqa."
        },
        {
          "english": "Alice writes letters.",
          "kl4": "owo Tawoqiqa calikaxu va xy gajisexa."
        },
        {
          "english": "Ben reads letters.",
          "kl4": "owo Liwoka calikaxu va xy dadygaqa."
        },
        {
          "english": "Ben writes books.",
          "kl4": "owo Liwoka gimoxydo va xy gajisexa."
        }
      ],
      "prompt": "owo Liwoka gimoxydo va xy dadygaqa.",
      "choices": [
        "Ben reads books.",
        "Alice writes books.",
        "Ben writes letters.",
        "Alice reads letters."
      ],
      "answer": 0
    },
    {
      "id": "kl4-v1-2-agglutinative-form",
      "model": "agglutinative",
      "task": "form",
      "examples": [
        {
          "english": "They play",
          "kl4": "numlolwyci"
        },
        {
          "english": "She played",
          "kl4": "numlolweme"
        },
        {
          "english": "They played",
          "kl4": "numlolwyme"
        }
      ],
      "prompt": "She plays",
      "choices": [
        "numlolwaci",
        "numlolwatu",
        "numlolweci",
        "numlolwetu"
      ],
      "answer": 2
    },
    {
      "id": "kl4-v1-2-agglutinative-sentence",
      "model": "agglutinative",
      "task": "sentence",
      "examples": [
        {
          "english": "Alice reads books.",
          "kl4": "oci musucezowe lyfagige Sozoxovo."
        },
        {
          "english": "Alice writes letters.",
          "kl4": "oci rymiwatowe miriqobu Sozoxovo."
        },
        {
          "english": "Ben reads letters.",
          "kl4": "oci musucezowe miriqobu Kecimo."
        },
        {
          "english": "Ben writes books.",
          "kl4": "oci rymiwatowe lyfagige Kecimo."
        }
      ],
      "prompt": "oci rymiwatowe miriqobu Kecimo.",
      "choices": [
        "Alice writes books.",
        "Alice reads letters.",
        "Ben writes letters.",
        "Ben reads books."
      ],
      "answer": 2
    },
    {
      "id": "kl4-v1-2-fusional-form",
      "model": "fusional",
      "task": "form",
      "examples": [
        {
          "english": "She plays",
          "kl4": "cytozefaga"
        },
        {
          "english": "They play",
          "kl4": "cytozefamy"
        },
        {
          "english": "She played",
          "kl4": "cytozefaxu"
        }
      ],
      "prompt": "They played",
      "choices": [
        "cytozefawa",
        "cytozefako",
        "cytozefady",
        "cytozefasa"
      ],
      "answer": 1
    },
    {
      "id": "kl4-v1-2-fusional-sentence",
      "model": "fusional",
      "task": "sentence",
      "examples": [
        {
          "english": "Alice reads books.",
          "kl4": "uhi qesnekfi Tarhanpu ninokatuvu."
        },
        {
          "english": "Alice writes letters.",
          "kl4": "uhi didiquwa Tarhanpu gynvumduvu."
        },
        {
          "english": "Ben reads letters.",
          "kl4": "uhi didiquwa Neluku ninokatuvu."
        },
        {
          "english": "Ben writes books.",
          "kl4": "uhi qesnekfi Neluku gynvumduvu."
        }
      ],
      "prompt": "uhi didiquwa Tarhanpu ninokatuvu.",
      "choices": [
        "Ben reads books.",
        "Ben writes letters.",
        "Alice reads letters.",
        "Alice writes books."
      ],
      "answer": 2
    }
  ]
};
