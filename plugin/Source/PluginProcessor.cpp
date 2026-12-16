#include "PluginProcessor.h"
#include "PluginEditor.h"

KReductionProcessor::KReductionProcessor()
    : AudioProcessor (BusesProperties().withInput ("Input", juce::AudioChannelSet::stereo(), true)
                                       .withOutput ("Output", juce::AudioChannelSet::stereo(), true)),
      apvts (*this, nullptr, "STATE", kp::layout())
{
    pGain = apvts.getRawParameterValue (kp::gain);  pBody = apvts.getRawParameterValue (kp::body);
    pSlay = apvts.getRawParameterValue (kp::slay);  pMix = apvts.getRawParameterValue (kp::mix);
    pInput = apvts.getRawParameterValue (kp::input); pOn = apvts.getRawParameterValue (kp::on);
}

bool KReductionProcessor::isBusesLayoutSupported (const BusesLayout& l) const
{
    const auto o = l.getMainOutputChannelSet();
    return (o == juce::AudioChannelSet::mono() || o == juce::AudioChannelSet::stereo()) && l.getMainInputChannelSet() == o;
}

void KReductionProcessor::prepareToPlay (double sr, int)
{
    {
        kred::Settings s0;
        s0.gainDb = pGain->load(); s0.bodyDb = pBody->load(); s0.slay = pSlay->load();
        s0.mix = pMix->load(); s0.inputDb = pInput->load(); s0.moduleOn = pOn->load() > 0.5f;
        dsp.setSettings (s0);   // reset() w prepare ustawia env = a(slay) z bieżących ustawień
    }
    dsp.prepare (sr);
    for (auto* s : { &sGain, &sMix, &sInput, &sSlay }) s->reset (sr, 0.05);
    sBody.reset (sr, 0.05);
    sGain.setCurrentAndTargetValue (pGain->load()); sMix.setCurrentAndTargetValue (pMix->load());
    sInput.setCurrentAndTargetValue (pInput->load()); sSlay.setCurrentAndTargetValue (pSlay->load());
    sBody.setCurrentAndTargetValue (pBody->load());
    setLatencySamples (0);
}

template <typename T>
void KReductionProcessor::process (juce::AudioBuffer<T>& buf)
{
    juce::ScopedNoDenormals nd;
    const int n = buf.getNumSamples(), nc = juce::jmin (buf.getNumChannels(), 2);
    sGain.setTargetValue (pGain->load()); sMix.setTargetValue (pMix->load());
    sInput.setTargetValue (pInput->load()); sSlay.setTargetValue (pSlay->load());
    sBody.setTargetValue (pBody->load());
    kred::Settings s;
    s.moduleOn = pOn->load() > 0.5f;
    s.bodyDb = sBody.skip (n);          // body przeliczane raz na blok
    double maxGr = 0.0;
    for (int i = 0; i < n; ++i)
    {
        s.gainDb = sGain.getNextValue(); s.mix = sMix.getNextValue();
        s.inputDb = sInput.getNextValue(); s.slay = sSlay.getNextValue();
        dsp.setSettings (s);
        double fr[2], gr[2] = { 0, 0 };
        for (int c = 0; c < nc; ++c) fr[c] = (double) buf.getSample (c, i);
        dsp.processFrame (fr, nc, gr);
        for (int c = 0; c < nc; ++c)
        {
            buf.setSample (c, i, (T) fr[c]);
            if (s.moduleOn) maxGr = juce::jmax (maxGr, s.gainDb - gr[c]);
        }
    }
    meterGr.store ((float) maxGr);
}

void KReductionProcessor::processBlock (juce::AudioBuffer<float>& b, juce::MidiBuffer&) { process (b); }
void KReductionProcessor::processBlock (juce::AudioBuffer<double>& b, juce::MidiBuffer&) { process (b); }

void KReductionProcessor::getStateInformation (juce::MemoryBlock& d)
{
    if (auto x = apvts.copyState().createXml()) copyXmlToBinary (*x, d);
}
void KReductionProcessor::setStateInformation (const void* data, int size)
{
    if (auto x = getXmlFromBinary (data, size)) apvts.replaceState (juce::ValueTree::fromXml (*x));
}

juce::AudioProcessorEditor* KReductionProcessor::createEditor() { return new KReductionEditor (*this); }

#if ! KRED_TESTER
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new KReductionProcessor(); }
#endif
