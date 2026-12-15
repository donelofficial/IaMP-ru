{
  "breakpoints": {
    "th075_window_key":{"addr":"0x603654","cavesize":6,"expected":"8b 45 0c 89 45 fc"},
    "th075_poll_keys":{"addr":"0x406e80","cavesize":6,"expected":"55 8b ec 83 ec 0c"},
    "th075_title_keys":{"addr":"0x43ac29","cavesize":7,"expected":"6a 1c b9 38 16 67 00"},
    "th075_empty_score":{"addr":"0x43071b","cavesize":9,"expected":"52 6a ff 8b 85 64 ff ff ff"},
    "th075_empty_record":{"addr":"0x42a897","cavesize":7,"expected":"51 8b 95 58 ff ff ff"},
    "th075_dialog":{"addr":"0x4134e0","cavesize":7,"expected":"c7 40 20 00 00 c0 40"},
    "th075_caption#in":{"addr":"0x4289b4","cavesize":5,"expected":"e8 c7 40 fe ff"},
    "th075_caption#show":{"addr":"0x428a31","cavesize":5,"expected":"e8 4a 40 fe ff"},
    "th075_caption#out":{"addr":"0x428b40","cavesize":5,"expected":"e8 3b 3f fe ff"}
  },
  "binhacks": {
    "th075_training_menu":{"addr":["0x448828","0x44891f"],"expected":"680000b442","code":"6800000a43"},
    "th075_training_stock":{"addr":"0x448a26","expected":"680000e442","code":"6800002243"},
    "th075_training_guard":{"addr":["0x448ac5","0x448b63","0x448bfe","0x448c9c"],"expected":"6800000a43","code":"6800003a43"},
    "th075_training_recovery":{"addr":"0x448d60","expected":"6800002243","code":"6800005243"},
    "th075_training_action":{"addr":["0x448e15","0x448eb3","0x448f4e","0x448fec"],"expected":"6800003a43","code":"6800006a43"},
    "th075_training_position":{"addr":["0x449086","0x449124"],"expected":"6800005243","code":"6800008143"},
    "th075_score_number":{"addr":["0x4318d4","0x42b154","0x42c2fe","0x42da1a"],"expected":"c645f40d c645f528 c645f647","code":"c645f464 c645f564 c645f664"},
    "th075_level_easy":{"addr":["0x429560","0x42957e"],"expected":"6a38","code":"6a3a"},
    "th075_level_normal":{"addr":["0x429577","0x429598"],"expected":"6880000000","code":"6872000000"},
    "th075_level_inactive":{"addr":"0x42950d","expected":"81ca00004000 81ca00400000 83ca40","code":"81caaeb4ba00 909090909090909090"},
    "th075_level_selected":{"addr":"0x429603","expected":"81ca0000ff00 81ca00ff0000 81caff000000","code":"81ca0000ff00 81ca00e00000 81ca68000000"},
    "th075_level_hard":{"addr":["0x429591","0x4295b5"],"expected":"68b4000000","code":"68ba000000"},
    "th075_ru_controls":{"addr":["0x657a64","0x657a70"],"expected":"636f6e6669672e696e6900","code":"72753037352e696e690000"},
    "th075_difficulty_offset":{"addr":["0x4294ea","0x4295e0"],"expected":"68 00 00 70 43","code":"68 00 00 87 43"},
    "th075_comment_size":{"addr":"0x426b81","expected":"6a 10","code":"6a 0e"},
    "th075_ru_font": {
      "addr":"0x41c0b1",
      "expected":"ff 15 44 70 65 00",
      "code":"e8 [th075_font] 90"
    },
    "th075_ru_glyph": {
      "addr":["0x41c22d","0x41c296"],
      "expected":"ff 15 3c 70 65 00",
      "code":"e8 [th075_glyph] 90"
    }
  }
}
