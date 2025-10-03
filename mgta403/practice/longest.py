# from math import inf


# def word_length(words):
#     # Return dictionary mapping words to their lengths
#     return {w: len(w) for w in words}


# def lonegest_words(words):
#     wl = word_length(words)
#     s = inf  # initial value for shortest word length
#     ns = inf  # initial value for next shortest word length
#     for w in wl.values():
#         if w < l:
#             nl = l
#             l = w
#         elif w < nl:
#             ls = w

#     return [l, nl]

# print(longest_words(["mouse", "king", "on"]))  # [5, 4]
# print(longest_words(["tax", "house", "mouse"]))  # [5, 5]
# print(longest_words(["purple", "red", "turquoise"]))  # [9, 6]
def longest_words(words):
    l = 0  # longest length
    nl = 0  # second longest length
    for word in words:
        length = len(word)
        if length > l:
            nl = l
            l = length
        elif length > nl and length != l:
            nl = length
    return [l, nl]


print(longest_words(["mouse", "king", "on"]))  # [5, 4]
print(longest_words(["tax", "house", "mouse"]))  # [5, 5]
print(longest_words(["purple", "red", "turquoise"]))
