import { capacityHeight, sampleText } from "./textareaCapacity";

afterEach(() => vi.restoreAllMocks());

function textareaWithWidth(width) {
  const el = document.createElement("textarea");
  document.body.appendChild(el);
  vi.spyOn(el, "getBoundingClientRect").mockReturnValue({ width, height: 0 });
  return el;
}

describe("textareaCapacity", () => {
  it("builds a sample of exactly the requested length", () => {
    expect(sampleText(2000)).toHaveLength(2000);
    expect(sampleText(10)).toHaveLength(10);
  });

  it("cannot measure without layout (jsdom, hidden element) and then sets nothing", () => {
    const el = textareaWithWidth(0);
    expect(capacityHeight(el, 2000)).toBeNull();
    const measurable = textareaWithWidth(400);
    expect(capacityHeight(measurable, 2000)).toBeNull(); // jsdom: the copy has no height
  });

  it("adds 10 % to the measured height of the 2000 characters", () => {
    const el = textareaWithWidth(400);
    el.style.boxSizing = "border-box";
    vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockReturnValue(1000);
    expect(capacityHeight(el, 2000)).toBe(1100);
  });

  it("leaves out padding and border when max-height limits the content box", () => {
    const el = textareaWithWidth(400);
    el.style.boxSizing = "content-box";
    el.style.paddingTop = "8px";
    el.style.paddingBottom = "8px";
    el.style.borderTopWidth = "1px";
    el.style.borderBottomWidth = "1px";
    vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockReturnValue(1000);
    expect(capacityHeight(el, 2000)).toBe(1100 - 18);
  });
});
