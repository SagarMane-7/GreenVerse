"use client";

import { useState } from 'react';
import { ChevronDown, ChevronUp, MessageCircle, Send, Bot, User } from 'lucide-react';

interface FAQ {
  id: string;
  question: string;
  answer: string;
  category: string;
}

interface ChatMessage {
  id: string;
  type: 'user' | 'bot';
  message: string;
  timestamp: Date;
}

const FAQ_DATA: FAQ[] = [
  {
    id: '1',
    category: 'Getting Started',
    question: 'What is GreenVerse?',
    answer: 'GreenVerse is the Digital MRV, audit and carbon pre-verification subsystem inside the wider GreenTrade platform. It processes submitted project evidence and records reviewable results; it does not issue verified credits by itself.'
  },
  {
    id: '2',
    category: 'Getting Started',
    question: 'How do I get started with GreenVerse?',
    answer: 'Create an account with the configured Supabase project, create an owned project, and submit baseline and current evidence from the Audit page. Missing credentials, metadata or scientific inputs remain unavailable and require manual review.'
  },
  {
    id: '3',
    category: 'AI Tools',
    question: 'What analysis does GreenVerse provide?',
    answer: 'GreenVerse computes input-derived image evidence such as EXIF metadata, GPS/time consistency, registration, SSIM, HSV vegetation coverage, heatmap and ELA artifacts. A deterministic fallback is labelled; no carbon quantity or authenticity claim is invented.'
  },
  {
    id: '4',
    category: 'AI Tools',
    question: 'How should I interpret the evidence score?',
    answer: 'The pre-verification evidence score is a configurable screening rubric based on metadata, GPS, capture-time and registration evidence. It is not AI confidence, authenticity proof, accredited verification or a carbon estimate.'
  },
  {
    id: '5',
    category: 'Trading',
    question: 'How does the marketplace work?',
    answer: 'The marketplace displays only authoritative records stored in the configured database. A fresh local database is empty; listing prices, ownership, payment settlement and retirement remain unavailable unless their providers and controls are configured.'
  },
  {
    id: '6',
    category: 'Trading',
    question: 'Are verified credits issued by GreenVerse?',
    answer: 'No. Automated analysis is pre-verification evidence only. CarbonEstimator returns insufficient data, and minting is blocked until a validated methodology, authorized issuer, approved audit and actual transaction receipt exist.'
  },
  {
    id: '7',
    category: 'Portfolio',
    question: 'How can I track my carbon portfolio?',
    answer: 'Our Portfolio feature provides comprehensive tracking of your carbon credit investments, offset history, and environmental impact. You can view real-time valuations, performance analytics, and sustainability metrics all in one dashboard.'
  },
  {
    id: '8',
    category: 'Portfolio',
    question: 'Can I track cryptocurrency investments related to carbon credits?',
    answer: 'No authoritative holdings are inferred from browser storage. Portfolio data is shown only from persisted records and remains unavailable when issuance and ownership cannot be established.'
  },
  {
    id: '9',
    category: 'Technology',
    question: 'What blockchain technology does GreenTrade use?',
    answer: 'The active integration can observe a configured chain receipt through a read-only RPC. It does not submit mint or retirement transactions, infer ownership, or claim that historical contracts are deployed or audited.'
  },
  {
    id: '10',
    category: 'Technology',
    question: 'Is my data secure on GreenTrade?',
    answer: 'The local MRV API enforces bearer authentication, project ownership, safe UUID paths, upload limits and structured errors. A full production security certification, distributed deployment hardening and regulatory compliance review remain outstanding.'
  },
  {
    id: '11',
    category: 'Sustainability',
    question: 'How does GreenTrade help with sustainability goals?',
    answer: 'GreenVerse provides reviewable evidence processing inside GreenTrade. It does not claim net-zero achievement, offset effectiveness or verified carbon removal from image analysis.'
  },
  {
    id: '12',
    category: 'Sustainability',
    question: 'What sustainable alternatives does GreenTrade recommend?',
    answer: 'Recommendations are not shown without a configured provider and measured inputs. The active MRV workflow reports evidence and limitations instead of inventing location-specific impacts.'
  }
];

const CATEGORIES = ['All', 'Getting Started', 'AI Tools', 'Trading', 'Portfolio', 'Technology', 'Sustainability'];

export default function Page() {
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [openFAQ, setOpenFAQ] = useState<string | null>(null);
  const [showChat, setShowChat] = useState(false);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([
    {
      id: '1',
      type: 'bot',
      message: 'The GreenVerse assistant is unavailable until a configured provider and reviewed knowledge source are connected. The FAQ above describes the active evidence workflow.',
      timestamp: new Date()
    }
  ]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const filteredFAQs = selectedCategory === 'All'
    ? FAQ_DATA
    : FAQ_DATA.filter(faq => faq.category === selectedCategory);

  const toggleFAQ = (id: string) => {
    setOpenFAQ(openFAQ === id ? null : id);
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      type: 'user',
      message: inputMessage.trim(),
      timestamp: new Date()
    };

    setChatMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const response = await fetch('/api/greentrade-chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: inputMessage.trim(),
          context: 'GreenVerse FAQ Support'
        }),
      });

      const data = await response.json();

      const botMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        message: data.response || 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date()
      };

      setChatMessages(prev => [...prev, botMessage]);
    } catch (error) {
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        message: 'Sorry, I\'m having trouble connecting right now. Please try again later or check our FAQ section above.',
        timestamp: new Date()
      };
      setChatMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-zinc-50 via-white to-zinc-100 dark:from-zinc-950 dark:via-zinc-900 dark:to-zinc-950">
      <div className="max-w-6xl mx-auto px-4 py-10">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-zinc-900 dark:text-zinc-100 mb-4">
            Frequently Asked Questions
          </h1>
          <p className="text-lg text-zinc-600 dark:text-zinc-400 max-w-2xl mx-auto">
            Find answers about GreenVerse evidence analysis, review, marketplace availability and the wider GreenTrade platform.
          </p>
        </div>

        {/* Category Filter */}
        <div className="flex flex-wrap gap-2 mb-8 justify-center">
          {CATEGORIES.map(category => (
            <button
              key={category}
              onClick={() => setSelectedCategory(category)}
              className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${selectedCategory === category
                ? 'bg-green-500 text-white'
                : 'bg-zinc-200 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 hover:bg-zinc-300 dark:hover:bg-zinc-700'
                }`}
            >
              {category}
            </button>
          ))}
        </div>

        {/* FAQ Section */}
        <div className="mb-12">
          <div className="space-y-4">
            {filteredFAQs.map(faq => (
              <div key={faq.id} className="bg-white dark:bg-zinc-900 rounded-lg border border-zinc-200 dark:border-zinc-800">
                <button
                  onClick={() => toggleFAQ(faq.id)}
                  className="w-full px-6 py-4 text-left flex items-center justify-between hover:bg-zinc-50 dark:hover:bg-zinc-800 transition-colors"
                >
                  <div>
                    <span className="inline-block px-2 py-1 text-xs font-medium bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300 rounded mb-2">
                      {faq.category}
                    </span>
                    <h3 className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
                      {faq.question}
                    </h3>
                  </div>
                  {openFAQ === faq.id ? (
                    <ChevronUp className="w-5 h-5 text-zinc-500" />
                  ) : (
                    <ChevronDown className="w-5 h-5 text-zinc-500" />
                  )}
                </button>
                {openFAQ === faq.id && (
                  <div className="px-6 pb-4">
                    <p className="text-zinc-600 dark:text-zinc-400 leading-relaxed">
                      {faq.answer}
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Chat Section */}
        <div className="bg-white dark:bg-zinc-900 rounded-2xl border border-zinc-200 dark:border-zinc-800 overflow-hidden">
          <div
            className="px-6 py-4 bg-gradient-to-r from-green-500 to-emerald-500 text-white cursor-pointer flex items-center justify-between"
            onClick={() => setShowChat(!showChat)}
          >
            <div className="flex items-center gap-3">
              <Bot className="w-6 h-6" />
              <div>
                <h3 className="font-semibold">GreenVerse assistant</h3>
                <p className="text-sm opacity-90">Provider unavailable until configured</p>
              </div>
            </div>
            <MessageCircle className="w-5 h-5" />
          </div>

          {showChat && (
            <div className="h-96 flex flex-col">
              {/* Chat Messages */}
              <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {chatMessages.map(message => (
                  <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div className={`flex items-start gap-2 max-w-[80%] ${message.type === 'user' ? 'flex-row-reverse' : ''}`}>
                      <div className={`w-8 h-8 rounded-full flex items-center justify-center ${message.type === 'user'
                        ? 'bg-green-500 text-white'
                        : 'bg-zinc-200 dark:bg-zinc-700 text-zinc-600 dark:text-zinc-400'
                        }`}>
                        {message.type === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                      </div>
                      <div className={`rounded-lg px-4 py-2 ${message.type === 'user'
                        ? 'bg-green-500 text-white'
                        : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100'
                        }`}>
                        <p className="text-sm">{message.message}</p>
                        <span className="text-xs opacity-70 mt-1 block">
                          {message.timestamp.toLocaleTimeString()}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
                {isLoading && (
                  <div className="flex justify-start">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-full bg-zinc-200 dark:bg-zinc-700 flex items-center justify-center">
                        <Bot className="w-4 h-4 text-zinc-600 dark:text-zinc-400" />
                      </div>
                      <div className="bg-zinc-100 dark:bg-zinc-800 rounded-lg px-4 py-2">
                        <div className="flex gap-1">
                          <div className="w-2 h-2 bg-zinc-400 rounded-full animate-bounce"></div>
                          <div className="w-2 h-2 bg-zinc-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                          <div className="w-2 h-2 bg-zinc-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Chat Input */}
              <div className="border-t border-zinc-200 dark:border-zinc-800 p-4">
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyPress={handleKeyPress}
                    placeholder="Ask about GreenVerse evidence and review..."
                    className="flex-1 px-3 py-2 border border-zinc-300 dark:border-zinc-600 rounded-lg bg-white dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-green-500"
                    disabled={isLoading}
                  />
                  <button
                    onClick={sendMessage}
                    disabled={!inputMessage.trim() || isLoading}
                    className="px-4 py-2 bg-green-500 hover:bg-green-600 disabled:bg-green-300 disabled:cursor-not-allowed text-white rounded-lg transition-colors flex items-center gap-2"
                  >
                    <Send className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
