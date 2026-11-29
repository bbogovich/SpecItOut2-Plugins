Issues and pull requests share one number sequence on a forge, and it only increases, so local #n can be
forge #n only in a repository that has used no number yet — or only numbers this migration used before it
was interrupted, which is how a rerun resumes (ADR-ISSUE-4). Everything but the creation fields (closing,
assignees, metadata, comments) is left to the ordinary sync that follows.
