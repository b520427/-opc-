"""Read-only diagnostic for the existing-review mobile publishing sequence."""
import json
import sys
from pathlib import Path

import test_modal_review as review

OUT = Path(__file__).resolve().parents[2] / "checkpoints" / "feedback-20261125-round3"
original_press = review.press


def diagnosed_press(locator, mobile):
    try:
        return original_press(locator, mobile)
    except Exception:
        page = locator.page
        facts = locator.evaluate("""el => {
          const r=el.getBoundingClientRect(), x=r.x+r.width/2, y=r.y+r.height/2;
          let hit=document.elementFromPoint(x,y), layers=[];
          while(hit) {
            layers.push({tag:hit.localName,cls:hit.className,act:hit.dataset.act||''});
            const child=hit.shadowRoot?.elementFromPoint(x,y);
            if(!child||child===hit) break;
            hit=child;
          }
          const host=document.querySelector('page-harness-root');
          return {control:{act:el.dataset.act,x,y,disabled:el.disabled},layers,
            scrollY,host:{parent:host.parentNode.id,popover:host.matches(':popover-open')},
            dialogs:[...document.querySelectorAll('dialog[open]')].map(d=>({
              id:d.id,phase:d.dataset.phase,modal:d.matches(':modal'),
              bounds:d.getBoundingClientRect().toJSON(),animation:getComputedStyle(d).animationName
            }))};
        }""")
        print(json.dumps(facts, ensure_ascii=False), flush=True)
        page.screenshot(path=OUT / "modal-readonly-failed.png")
        raise


review.press = diagnosed_press
try:
    review.verify(False, "b672778b0069")
except Exception as error:
    print("DIAGNOSTIC FAILED:", type(error).__name__, flush=True)
    sys.exit(1)
