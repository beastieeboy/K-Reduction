#include "PluginEditor.h"
#include "Params.h"

KnobLook::KnobLook() {
    setColour(juce::Slider::textBoxTextColourId, Theme::text);
    setColour(juce::Slider::textBoxOutlineColourId, juce::Colours::transparentBlack);
}

void KnobLook::drawRotarySlider(juce::Graphics& g, int x, int y, int w, int h, float pos, float a0, float a1, juce::Slider&) {
    auto r = juce::Rectangle<float>((float) x, (float) y, (float) w, (float) h).reduced(8.0f);
    const float rad = juce::jmin(r.getWidth(), r.getHeight()) / 2.0f;
    const auto c = r.getCentre();
    const float ang = a0 + pos * (a1 - a0);
    juce::Path track, val;
    track.addCentredArc(c.x, c.y, rad, rad, 0.0f, a0, a1, true);
    val.addCentredArc(c.x, c.y, rad, rad, 0.0f, a0, ang, true);
    g.setColour(Theme::panel.brighter(0.15f));
    g.strokePath(track, juce::PathStrokeType(5.0f, juce::PathStrokeType::curved, juce::PathStrokeType::rounded));
    g.setColour(Theme::accent);
    g.strokePath(val, juce::PathStrokeType(5.0f, juce::PathStrokeType::curved, juce::PathStrokeType::rounded));
    g.setColour(Theme::panel.brighter(0.05f));
    g.fillEllipse(juce::Rectangle<float>(rad * 1.5f, rad * 1.5f).withCentre(c));
    const juce::Point<float> tip = c.getPointOnCircumference(rad * 0.6f, ang);
    g.setColour(Theme::text);
    g.drawLine({ c.getPointOnCircumference(rad * 0.2f, ang), tip }, 3.0f);
}

void KnobLook::drawToggleButton(juce::Graphics& g, juce::ToggleButton& b, bool, bool) {
    auto r = b.getLocalBounds().toFloat().reduced(2.0f);
    g.setColour(b.getToggleState() ? Theme::accent : Theme::panel.brighter(0.15f));
    g.fillRoundedRectangle(r, 6.0f);
    g.setColour(b.getToggleState() ? Theme::bg : Theme::dim);
    g.setFont(juce::FontOptions(14.0f, juce::Font::bold));
    g.drawText(b.getButtonText(), r, juce::Justification::centred);
}

KReductionEditor::KReductionEditor(KReductionProcessor& p) : AudioProcessorEditor(p), proc(p) {
    const char* ids[4] = { ParamID::gain, ParamID::body, ParamID::slay, ParamID::mix };
    const char* names[4] = { "GAIN", "BODY", "SLAY", "MIX" };
    for (int i = 0; i < 4; ++i) {
        knobs[i].setLookAndFeel(&look);
        knobs[i].setSliderStyle(juce::Slider::RotaryHorizontalVerticalDrag);
        knobs[i].setTextBoxStyle(juce::Slider::TextBoxBelow, false, 80, 20);
        addAndMakeVisible(knobs[i]);
        att[i] = std::make_unique<SA>(proc.apvts, ids[i], knobs[i]);
        labels[i].setText(names[i], juce::dontSendNotification);
        labels[i].setJustificationType(juce::Justification::centred);
        labels[i].setColour(juce::Label::textColourId, Theme::dim);
        labels[i].setFont(juce::FontOptions(13.0f, juce::Font::bold));
        addAndMakeVisible(labels[i]);
    }
    onBtn.setLookAndFeel(&look);
    addAndMakeVisible(onBtn);
    onAtt = std::make_unique<juce::AudioProcessorValueTreeState::ButtonAttachment>(proc.apvts, ParamID::on, onBtn);
    setSize(560, 300);
    startTimerHz(50);
}

KReductionEditor::~KReductionEditor() {
    for (auto& k : knobs) k.setLookAndFeel(nullptr);
    onBtn.setLookAndFeel(nullptr);
}

void KReductionEditor::timerCallback() {
    const float gr = proc.grMeterDb.load();
    grShown = gr < grShown ? gr : grShown + 0.25f * (gr - grShown);
    repaint(meterArea);
}

void KReductionEditor::paint(juce::Graphics& g) {
    g.fillAll(Theme::bg);
    g.setColour(Theme::text);
    g.setFont(juce::FontOptions(22.0f, juce::Font::bold));
    g.drawText("K-REDUCTION", 20, 14, 300, 28, juce::Justification::centredLeft);
    g.setColour(Theme::dim);
    g.setFont(juce::FontOptions(12.0f));
    g.drawText("Kolektyw", 20, 40, 300, 16, juce::Justification::centredLeft);
    // miernik GR (0 .. -30 dB)
    auto m = meterArea.toFloat();
    g.setColour(Theme::panel);
    g.fillRoundedRectangle(m, 4.0f);
    const float frac = juce::jlimit(0.0f, 1.0f, -grShown / 30.0f);
    g.setColour(Theme::accent);
    g.fillRoundedRectangle(m.withWidth(m.getWidth() * frac), 4.0f);
    g.setColour(Theme::text);
    g.setFont(juce::FontOptions(12.0f));
    g.drawText("GR " + juce::String(grShown, 1) + " dB", meterArea.reduced(8, 0), juce::Justification::centredRight);
}

void KReductionEditor::resized() {
    auto r = getLocalBounds().reduced(20);
    auto top = r.removeFromTop(44);
    onBtn.setBounds(top.removeFromRight(64).withSizeKeepingCentre(64, 30));
    meterArea = r.removeFromBottom(22);
    r.removeFromBottom(10);
    const int w = r.getWidth() / 4;
    for (int i = 0; i < 4; ++i) {
        auto c = r.removeFromLeft(w).reduced(6, 0);
        labels[i].setBounds(c.removeFromTop(20));
        knobs[i].setBounds(c);
    }
}
