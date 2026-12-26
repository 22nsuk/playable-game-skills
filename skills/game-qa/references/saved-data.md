# Saved data and settings

Use this after changing saved progress, unlocks or stored settings. Run the project's own save and progression tests as soon as the change is in. A fault found in the final run casts doubt on everything checked in between. Work on disposable profiles, and cover only the rows the change can reach.

| Case | Expected result |
| --- | --- |
| A save written by the version players have | It loads and play continues from the same place. Produce it by playing that version. |
| A new field is missing | It gets a defined default. |
| A value outside the field's declared type or range, such as a fraction in a whole-number field | It is rejected or repaired without a crash. |
| Several modes | Progress is shared or kept separate exactly as the game intends. |
| An unlock is cleared while its choice is selected | The choice that is now locked is left for an allowed one. |
| Old progress already proves something a new feature rewards | It is credited once. This includes progress whose original save the game has since cleared, when an unlock or another record still proves it. |
| The player quits or reloads right after earning a record, reward or unlock, or midway through a run | What the game has announced is still there, unless losing it is part of the design. Save it when it is earned, not when a later screen closes. |
| Load, then save again | Nothing that other code or players rely on is lost or reordered. |

Check the result in play as well as in the file. Continue, change a setting, quit and return. A test that writes and reads only the new format cannot establish compatibility.
